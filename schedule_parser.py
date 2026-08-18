# schedule_parser.py
"""教务系统课表原始数据解析（纯函数，与 extract_schedule.js 规则一致，已用真实数据验证）。"""

import re


def is_class_info(token, teaching_target):
    """判断字段是否为班级信息（如 "国贸2301(21),金融2301(28)"、"计算机2402-03"、"第3实验班"）。"""
    if not token:
        return False
    names = [re.sub(r"\(\d+\)$", "", s) for s in token.split(",")]
    targets = (teaching_target or "").split(",")
    if any(n in targets for n in names):
        return True
    stripped = re.sub(r"\(\d+\)", "", token)
    return "班" in token or bool(re.search(r"\d{4}", stripped))


def parse_arranged_list(arranged_list):
    """解析 getMyScheduleDetail.do 返回的 arrangedList。

    输出行：[课程名称, 星期, 开始节数, 结束节数, 老师, 地点, 周数]
    明细行格式：<周数> <老师> <校区> <地点> [班级信息(仅实验课有)]
    """
    rows = []
    for item in arranged_list:
        teacher = ""
        parts = (item.get("weeksAndTeachers") or "").split("/")
        if parts:
            teacher = re.sub(r"\[.*?\]", "", parts[-1])
        teaching_target = item.get("teachingTarget") or ""
        base = [item["courseName"], item["dayOfWeek"], item["beginSection"], item["endSection"]]

        details = item.get("titleDetail") or []
        if len(details) <= 1:
            rows.append(base + [teacher, "", ""])
            continue

        for d in details[1:]:  # 跳过索引0（汇总信息）
            if not d or not d[0].isdigit():
                continue
            d_parts = d.split(" ")
            weeks_raw = d_parts[0]
            # 实验课最后一个字段是班级信息而非地点，需剔除
            if len(d_parts) > 1 and is_class_info(d_parts[-1], teaching_target):
                d_parts.pop()
            location = d_parts[-1] if len(d_parts) > 1 else ""
            if location.endswith("校区"):
                location = "待定"
            # 实验课的 weeksAndTeachers 中没有老师，从明细行第2个字段补充
            if not teacher and len(d_parts) > 3 and not d_parts[1].endswith("校区"):
                teacher = d_parts[1]
            weeks = weeks_raw.replace(",", "、").replace("(", "").replace(")", "")
            rows.append(base + [teacher, location, weeks])
    return rows


def merge_multi_room(rows):
    """合并除地点外完全相同的记录（同一课程因人数多安排在多个教室）。

    判定键：课程名称、星期、开始/结束节数、老师、周数；地点用 " / " 连接。
    返回 (合并后的列表, 合并组信息列表[(名称, 周数, [地点...])])。
    """
    merged = {}
    order = []
    for r in rows:
        key = (r[0], r[1], r[2], r[3], r[4], r[6])
        if key in merged:
            if r[5] and r[5] not in merged[key][5]:
                merged[key][5].append(r[5])
        else:
            merged[key] = r[:5] + [[r[5]] if r[5] else []] + [r[6]]
            order.append(key)
    result, groups = [], []
    for key in order:
        name, day, begin, end, teacher, places, weeks = merged[key]
        if len(places) > 1:
            groups.append((name, weeks, places))
        result.append([name, day, begin, end, teacher, " / ".join(places), weeks])
    return result, groups
