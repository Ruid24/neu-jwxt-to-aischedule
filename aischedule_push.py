# aischedule_push.py
"""小爱课程表推送。

函数 export_to_aischedule 移植自 CreamPig233/neu_wisedu2wakeup
（https://github.com/CreamPig233/neu_wisedu2wakeup），
其中浑南校区下午 7、8 节时间已修正为 16:00-16:45 / 16:55-17:40。
"""

import base64
import json
import re
import sys

import colorama
import requests


def export_to_aischedule(list_for_csv, termname, campuscode, first_day):
    print(colorama.Fore.YELLOW + "===========警告=============")
    print(colorama.Fore.YELLOW + "导出到小爱课程表属于实验性功能，可能存在导入失败等情况，请谨慎使用！")
    print(colorama.Fore.YELLOW + "当前支持MIUI/HyperOS系统中自带的小爱课程表 与 小爱课程表独立版app")
    print("请仔细阅读下述操作方法，")
    print("1. 打开小爱课程表，(独立版需要登录)，点击右下角头像按钮进入课程表设置")
    print("2. 将页面滑到最下面，点击“开始新学期”下方空白处5次，进入Debug页面")
    print("3. 点击“点击获取UserInfo”，在弹窗中点击复制")
    print("4. 将复制得到的调试数据输入到下方")
    print("============================")
    debug_info = input("请输入调试数据：")
    try:
        debug_info = json.loads(debug_info)
    except json.JSONDecodeError:
        print(colorama.Fore.RED + "数据格式错误，失败。")
        input("按回车键退出程序...")
        sys.exit(-1)

    source_miui = False
    source_app = False

    try:
        info_userid = debug_info["userId"]
        if info_userid == 0:
            print(colorama.Fore.RED + "userId无效，失败，请检查是否登录。")
            input("按回车键退出程序...")
            sys.exit(-1)
        info_deviceId = debug_info["deviceId"]
        info_authorization = debug_info["authorization"]
        info_useragent = debug_info["userAgent"]
        urlroot = "https://i.xiaomixiaoai.com"
        source_miui = True
        sourceName = "course-app-miui"
        print(colorama.Fore.LIGHTBLACK_EX + "检测来源为系统自带小爱课程表")
    except KeyError:
        try:
            appId = debug_info["appId"]
            serviceToken = debug_info["serviceToken"]
            if serviceToken == "":
                print(colorama.Fore.RED + "serviceToken无效，失败，请检查是否登录。")
                input("按回车键退出程序...")
                sys.exit(-1)
            scope_data = base64.b64encode(json.dumps({"d": debug_info["deviceId"]}).encode("utf-8")).decode("ascii")

            info_authorization = f"AO-TOKEN-V1 dev_app_id:{appId},scope_data:{scope_data},access_token:{serviceToken}"
            urlroot = "https://i.ai.mi.com"
            source_app = True
            sourceName = "course-app-aiSchedule"
            print(colorama.Fore.LIGHTBLACK_EX + "检测来源为小爱课程表独立版app")
        except KeyError:
            print(colorama.Fore.RED + "数据缺失，失败。")
            input("按回车键退出程序...")
            sys.exit(-1)

    # 添加课表
    if source_miui:
        headers = {
            "accept": "application/json",
            "content-type": "application/json",
            "access-control-allow-origin": "true",
            "user-agent": info_useragent,
            "authorization": info_authorization
        }
    if source_app:
        headers = {
            "content-type": "application/json",
            "access-control-allow-origin": "true",
            "authorization": info_authorization
        }
    response = requests.post(
        url=urlroot + "/course-multi-auth/table",
        headers = headers,
        json={
            "name": termname,
            "current": 0,
            "sourceName": sourceName
        })
    responsecode = response.json()["code"]
    if responsecode != 0:
        print(colorama.Fore.RED + "课表创建失败")
        desc = response.json()["desc"]
        if desc == "course table name exist":
            print(colorama.Fore.RED + "已存在同名课表，请先删除已有课表后重试\n课表名称：" + termname)
        elif desc == "table num over max size":
            print(colorama.Fore.RED + "课表数量已达上限，请删除不需要的课表后重试")
        else:
            print(colorama.Fore.RED + "错误码：" + str(response.json()["code"]) + "，错误原因：" + desc)
        input("按回车键退出程序...")
        sys.exit(-1)
    ctId = response.json()["data"]
    if ctId == "0":
        print(colorama.Fore.RED +  "课表创建失败，错误原因：" + response.json()["desc"])
        input("按回车键退出程序...")
        sys.exit(-1)

    print("课表创建成功，课表名称：" + termname)


    #获取课表配置
    if source_miui:
        headers = {
            "content-type": "application/json",
            "user-agent": info_useragent,
            "authorization": info_authorization
        }
    if source_app:
        headers = {
            "content-type": "application/json",
            "access-control-allow-origin": "true",
            "authorization": info_authorization
        }
    response = requests.get(
        url=f"{urlroot}/course-multi-auth/table?ctId={ctId}&sourceName={sourceName}",
        headers = headers)
    responsecode = response.json()["code"]
    if responsecode != 0:
        print(colorama.Fore.RED + "获取课表配置失败")
        print(colorama.Fore.RED + "错误码：" + str(response.json()["code"]) + "，错误原因：" + response.json()["desc"])
        input("按回车键退出程序...")
        sys.exit(-1)
    settingId=response.json()["data"]["setting"]["id"]
    print("获取课表配置成功")

    #修改课表配置
    if campuscode == "00":
        #南湖校区时间表
        sections = r'[{"i":1,"s":"08:00","e":"08:45"},{"i":2,"s":"08:55","e":"09:40"},{"i":3,"s":"10:00","e":"10:45"},{"i":4,"s":"10:55","e":"11:40"},{"i":5,"s":"14:00","e":"14:45"},{"i":6,"s":"14:55","e":"15:40"},{"i":7,"s":"16:00","e":"16:45"},{"i":8,"s":"16:55","e":"17:40"},{"i":9,"s":"18:30","e":"19:15"},{"i":10,"s":"19:25","e":"20:10"},{"i":11,"s":"20:20","e":"21:05"},{"i":12,"s":"21:15","e":"22:00"}]'
    elif campuscode == "01":
        #浑南校区时间表
        sections = r'[{"i":1,"s":"08:30","e":"09:15"},{"i":2,"s":"09:25","e":"10:10"},{"i":3,"s":"10:30","e":"11:15"},{"i":4,"s":"11:25","e":"12:10"},{"i":5,"s":"14:00","e":"14:45"},{"i":6,"s":"14:55","e":"15:40"},{"i":7,"s":"16:00","e":"16:45"},{"i":8,"s":"16:55","e":"17:40"},{"i":9,"s":"18:30","e":"19:15"},{"i":10,"s":"19:25","e":"20:10"},{"i":11,"s":"20:20","e":"21:05"},{"i":12,"s":"21:15","e":"22:00"}]'

    if source_miui:
        headers = {
            "accept": "application/json",
            "content-type": "application/json",
            "origin": "https://i.xiaomixiaoai.com",
            "referer": "https://i.xiaomixiaoai.com/h5/precache/ai-schedule/",
            "user-agent": info_useragent,
            "authorization": info_authorization
        }
    if source_app:
        headers = {
            "accept": "application/json",
            "content-type": "application/json",
            "access-control-allow-origin": "true",
            "authorization": info_authorization
        }

    response = requests.put(
        url=f"{urlroot}/course-multi-auth/table",
        headers=headers,
        json={
            "ctId": ctId,
            "deviceId": info_deviceId,
            "name":termname,
            "sourceName": sourceName,
            "userId": info_userid,
            "setting": {
                "afternoonNum":4,
                "extend":r'{"startSemester":"' + str(first_day) + r'","degree":"本科/专科","showNotInWeek":true,"bgSetting":{"name":"default","opacity":1}}',
                "id":settingId,
                "isWeekend":1,
                "morningNum":4,
                "nightNum":4,
                "presentWeek":1,
                "school":"{}",
                "sections":sections,
                "speak":1,
                "startSemester":str(first_day),
                "totalWeek":20,
                "weekStart":7
            }})
    responsecode = response.json()["code"]
    if responsecode != 0:
        print(colorama.Fore.RED + "修改课表配置失败")
        print(colorama.Fore.RED + "错误码：" + str(response.json()["code"]) + "，错误原因：" + response.json()["desc"])
        input("按回车键退出程序...")
        sys.exit(-1)
    print("课表配置修改成功")

    #添加课程
    print("正在添加课程...")
    if source_miui:
        headers = {
            "accept": "application/json",
            "content-type": "application/json",
            "origin": "https://i.xiaomixiaoai.com",
            "referer": "https://i.xiaomixiaoai.com/h5/precache/ai-schedule/",
            "user-agent": info_useragent,
            "authorization": info_authorization
        }
    if source_app:
        headers = {
            "accept": "application/json",
            "content-type": "application/json",
            "access-control-allow-origin": "true",
            "authorization": info_authorization
        }
    url = f"{urlroot}/course-multi-auth/courseInfo?sourceName={sourceName}"

    def explain_duplicate_lesson(duplicate_lesson):
        name = duplicate_lesson["name"]
        position = duplicate_lesson["position"]
        weeks = duplicate_lesson["weeks"]
        sections = duplicate_lesson["sections"]
        day = duplicate_lesson["day"]
        return f"课程名称：{name}，上课地点：{position}，上课周数：{weeks}，星期：{day}，上课节数：{sections}"

    lesson_color_style = [
        "{\"color\":\"#00A6F2\",\"background\":\"#E5F4FF\"}",
        "{\"color\":\"#FC6B50\",\"background\":\"#FDEBDE\"}",
        "{\"color\":\"#3CB3C8\",\"background\":\"#DEFBF8\"}",
        "{\"color\":\"#7D7AEA\",\"background\":\"#EDEDFF\"}",
        "{\"color\":\"#FF9900\",\"background\":\"#FCEBCD\"}",
        "{\"color\":\"#EF5B75\",\"background\":\"#FFEFF0\"}",
        "{\"color\":\"#5B8EFF\",\"background\":\"#EAF1FF\"}",
        "{\"color\":\"#F067BB\",\"background\":\"#FFEDF8\"}",
        "{\"color\":\"#29BBAA\",\"background\":\"#E2F8F3\"}",
        "{\"color\":\"#CBA713\",\"background\":\"#FFF8C8\"}",
        "{\"color\":\"#B967E3\",\"background\":\"#F9EDFF\"}",
        "{\"color\":\"#6E8ADA\",\"background\":\"#F3F2FD\"}"
    ]

    duplicate_lesson = []
    for row in list_for_csv:
        weeks = row[6].split("、")
        rawweek = ""
        for week in weeks:
            if week.endswith("周"):
                numbers = re.findall(r'\d+', week)
                if len(numbers) >= 2:
                    start = int(numbers[0])
                    end = int(numbers[1])
                    result = list(range(start, end + 1))
                    rawweek = rawweek + ',' + ','.join(str(i) for i in range(start, end + 1))
                elif len(numbers) == 1:
                    rawweek = rawweek + ',' + numbers[0]
            elif week.endswith("单"):
                numbers = re.findall(r'\d+', week)
                if len(numbers) >= 2:
                    start = int(numbers[0])
                    end = int(numbers[1])
                    result = [i for i in range(start, end + 1) if i % 2 != 0]
                    rawweek = rawweek + ',' + ','.join(str(i) for i in result)
                elif len(numbers) == 1:
                    rawweek = rawweek + ',' + numbers[0]
            elif week.endswith("双"):
                numbers = re.findall(r'\d+', week)
                if len(numbers) >= 2:
                    start = int(numbers[0])
                    end = int(numbers[1])
                    result = [i for i in range(start, end + 1) if i % 2 == 0]
                    rawweek = rawweek + ',' + ','.join(str(i) for i in result)
                elif len(numbers) == 1:
                    rawweek = rawweek + ',' + numbers[0]
        rawweek = rawweek.lstrip(',')
        data = {
            "ctId": ctId,
            "course": {
                "name": row[0],
                "position": row[5],
                "teacher": row[4],
                "extend": "",
                "weeks": rawweek,
                "day": [1,2,3,4,5,6,7][row[1]-1],
                "style": lesson_color_style[abs(hash(row[0]))%12],
                "sections": ','.join(str(i) for i in range(row[2], row[3] + 1))
            },
            "userId": info_userid,
            "deviceId": info_deviceId,
            "sourceName": sourceName
        }
        response = requests.post(url, headers=headers, json=data)

        #检查重复课程
        desc = response.json()["desc"]

        if desc == "course info has overlap":
            print(colorama.Fore.RED + "添加课程失败，存在重复课程")
            print(colorama.Fore.RED + "跳过该课程继续导入剩余课程")
            duplicate_lesson.append(data["course"])
            continue

        responsecode = response.json()["code"]
        if responsecode != 0:
            print(colorama.Fore.RED + "添加课程失败")
            desc = response.json()["desc"]
            print(colorama.Fore.RED + "错误码：" + str(response.json()["code"]) + "，错误原因：" +desc)
            print("导入课程信息时出错：" + str(data["course"]) )
            input("按回车键退出程序...")
            sys.exit(-1)

    if len(duplicate_lesson) > 0:
        print(colorama.Fore.YELLOW + "以下课程因与其他课程时间冲突，导入失败，请检查：")
        for lesson in duplicate_lesson:
            print(colorama.Fore.YELLOW + explain_duplicate_lesson(lesson))
    else:
        print(colorama.Fore.GREEN + "如果不出意外，课程表已成功导入")
    print(colorama.Fore.GREEN + "请退出小爱课程表并重新进入，点击右上角切换课表，即可看到新导入的课表")
    print(colorama.Fore.YELLOW + "提示：导入后请与教务系统中的课程表进行比对。如存在区别，请以教务系统显示为准！" + colorama.Style.RESET_ALL)
    input("按回车键退出程序...")
