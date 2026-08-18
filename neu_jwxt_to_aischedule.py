# neu_jwxt_to_aischedule.py
"""东北大学教务系统课表 → 小爱课程表 一体化导入工具。

使用环境：校园网 或 已连接 OpenVPN。
流程：启动浏览器 → 用户登录教务系统 → 自动抓取课表 → 预览确认 → 推送小爱课程表。
"""

import csv
import os
import sys
from datetime import datetime

import colorama
import prettytable

from aischedule_push import export_to_aischedule
from cdp_browser import (CDPClient, fetch_schedule_data, find_browser,
                         free_port, launch_browser, wait_for_login)
from schedule_parser import merge_multi_room, parse_arranged_list

colorama.init(autoreset=True)

JWXT_URL = "http://jwxt.neu.edu.cn"


def app_dir():
    """exe 或脚本所在目录（browser_profile 与 CSV 备份存放处）。"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def main():
    print("========== 东北大学课表 → 小爱课程表 导入工具 ==========")
    print("使用环境：校园网 或 已连接 OpenVPN")
    print(colorama.Fore.YELLOW + "提示：本工具仅提供辅助作用，导入后请与教务系统核对，以教务系统显示为准！")
    print("======================================================")

    browser = find_browser()
    if not browser:
        print(colorama.Fore.RED + "未找到 Edge 或 Chrome 浏览器，请安装后重试。")
        input("按回车键退出程序...")
        sys.exit(1)

    port = free_port()
    profile = os.path.join(app_dir(), "browser_profile")
    print(f"正在启动浏览器 ({os.path.basename(browser)}) ...")
    proc = launch_browser(browser, profile, port, JWXT_URL)

    try:
        client = CDPClient(port)
    except Exception as e:
        print(colorama.Fore.RED + f"无法连接到浏览器调试端口：{e}")
        proc.terminate()
        input("按回车键退出程序...")
        sys.exit(1)

    print("请在打开的浏览器窗口中登录教务系统（微信扫码或账号密码）...")
    while True:
        try:
            info = wait_for_login(client, timeout=300)
            break
        except TimeoutError:
            choice = input(colorama.Fore.YELLOW
                           + "等待登录超时。按回车重新等待，输入 q 退出: ").strip().lower()
            if choice == "q":
                proc.terminate()
                sys.exit(1)

    print(f"\n欢迎您，{info['userName']} ({info['userId']})！")
    print(f"当前学期为：{info['termName']} ({info['termCode']})")
    term = input("如需更改学期请输入学期代码 (格式如2026-2027-1)，否则直接回车: ").strip() or info["termCode"]

    print(f"正在获取 {term} 的课表...")
    data = fetch_schedule_data(client, term)
    arranged = data["arrangedList"]
    if not arranged:
        print(colorama.Fore.RED + "该学期未获取到课程，课表可能尚未发布。")
        input("按回车键退出程序...")
        proc.terminate()
        sys.exit(1)

    rows = parse_arranged_list(arranged)
    rows = [r for r in rows if r[6].strip()]  # 跳过无周数信息的记录
    rows, groups = merge_multi_room(rows)
    if groups:
        print(f"检测到 {len(groups)} 组同一课程多教室记录，已合并：")
        for name, weeks, places in groups:
            print(f"  {name} ({weeks}) -> {' / '.join(places)}")

    table = prettytable.PrettyTable()
    table.field_names = ["课程名称", "星期", "开始节数", "结束节数", "老师", "地点", "周数"]
    for r in rows:
        table.add_row(r)
    print(table)

    termname = input(f"课表名称 (直接回车使用 {term}): ").strip() or term
    campus_guess = data["campusCode"] if data["campusCode"] in ("00", "01") else "00"
    default_campus = "2" if campus_guess == "01" else "1"
    print("校区作息时间：1. 南湖校区  2. 浑南校区")
    campus = input(f"请选择校区(输入数字1或2，直接回车使用{'浑南' if campus_guess == '01' else '南湖'}): ").strip() or default_campus
    campuscode = {"1": "00", "2": "01"}[campus] if campus in ("1", "2") else campus_guess

    first_day_str = str(data["firstDay"]).split(" ")[0]
    first_day_dt = datetime.strptime(first_day_str, "%Y-%m-%d")
    weekday_name = "一二三四五六日"[first_day_dt.weekday()]
    print(f"开学第一天：{first_day_str} 星期{weekday_name}")
    first_day = int(first_day_dt.timestamp()) * 1000

    csv_path = os.path.join(app_dir(), f"schedule_{term}.csv")
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["课程名称", "星期", "开始节数", "结束节数", "老师", "地点", "周数"])
        w.writerows(rows)
    print(f"已保存备份：{csv_path}")

    export_to_aischedule(rows, termname, campuscode, first_day)
    proc.terminate()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        print(colorama.Fore.RED + "程序运行出现预料之外的异常，错误信息：\n" + traceback.format_exc())
        input("按回车键退出程序...")
        sys.exit(1)
