import sys
import os

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from schedule_parser import is_class_info, parse_arranged_list, merge_multi_room


def make_item(**kw):
    base = dict(
        courseName="X", dayOfWeek=1, beginSection=1, endSection=2,
        weeksAndTeachers="", teachingTarget="", titleDetail=[],
    )
    base.update(kw)
    return base


class TestIsClassInfo:
    @pytest.mark.parametrize("token,target", [
        ("国贸2301(21),金融2301(28),金融2302(26)", "金融2302,国贸2301,金融2301"),
        ("计算机2402-03", "计算机2402-03"),
        ("第3实验班", ""),
        ("金融2301", "金融2302,国贸2301,金融2301"),
    ])
    def test_class_tokens(self, token, target):
        assert is_class_info(token, target) is True

    @pytest.mark.parametrize("token,target", [
        ("1号B403-微机室", "金融2302,国贸2301,金融2301"),
        ("信息化管理实验室(文管学馆B208)", "金融2302,国贸2301,金融2301"),
        ("浑南校区", "金融2302"),
        ("", ""),
    ])
    def test_non_class_tokens(self, token, target):
        assert is_class_info(token, target) is False


class TestParseArrangedList:
    def test_normal_multi_room(self):
        item = make_item(
            courseName="证券投资课程设计", dayOfWeek=5, beginSection=9, endSection=12,
            weeksAndTeachers="10周[实践]/吴冬梅[主讲]",
            teachingTarget="金融2302,经济2301,金融2301",
            titleDetail=["经济2301,金融2301-02", "证券投资课程设计 A113472",
                         "10周 吴冬梅 浑南校区 1号B405-微机室",
                         "10周 吴冬梅 浑南校区 1号B403-微机室",
                         "考查 / 五级制"])
        rows = parse_arranged_list([item])
        assert rows == [
            ["证券投资课程设计", 5, 9, 12, "吴冬梅", "1号B405-微机室", "10周"],
            ["证券投资课程设计", 5, 9, 12, "吴冬梅", "1号B403-微机室", "10周"],
        ]

    def test_experimental_course(self):
        # 实验课：明细行末尾是班级信息（剔除），weeksAndTeachers 无老师（从明细行补充）
        item = make_item(
            courseName="[实]行为金融与有效市场实验-认识市场的无效性",
            dayOfWeek=3, beginSection=5, endSection=8,
            weeksAndTeachers="11周[]/",
            teachingTarget="金融2302,国贸2301,金融2301",
            titleDetail=["[实]行为金融与有效市场实验-认识市场的无效性",
                         "11周 史云 浑南校区 信息化管理实验室(文管学馆B208) 国贸2301(21),金融2301(28),金融2302(26)"])
        rows = parse_arranged_list([item])
        assert rows == [["[实]行为金融与有效市场实验-认识市场的无效性", 3, 5, 8,
                         "史云", "信息化管理实验室(文管学馆B208)", "11周"]]

    def test_tbd_location(self):
        # 明细行无教室（以校区结尾）→ 待定
        item = make_item(
            courseName="形势与政策（4）", dayOfWeek=4, beginSection=9, endSection=10,
            weeksAndTeachers="10-11周[]/张小秋[主讲]",
            titleDetail=["形势与政策（4） A000000", "10-11周 张小秋 浑南校区"])
        rows = parse_arranged_list([item])
        assert rows == [["形势与政策（4）", 4, 9, 10, "张小秋", "待定", "10-11周"]]

    def test_no_detail(self):
        item = make_item(courseName="无安排课程", titleDetail=["无安排课程"])
        rows = parse_arranged_list([item])
        assert rows == [["无安排课程", 1, 1, 2, "", "", ""]]


class TestMergeMultiRoom:
    def test_merge_and_groups(self):
        rows = [
            ["证券投资课程设计", 5, 9, 12, "吴冬梅", "1号B405-微机室", "10周"],
            ["证券投资课程设计", 5, 9, 12, "吴冬梅", "1号B403-微机室", "10周"],
            ["证券投资课程设计", 2, 5, 8, "吴冬梅", "1号B409-微机室", "10周"],
        ]
        merged, groups = merge_multi_room(rows)
        assert merged == [
            ["证券投资课程设计", 5, 9, 12, "吴冬梅", "1号B405-微机室 / 1号B403-微机室", "10周"],
            ["证券投资课程设计", 2, 5, 8, "吴冬梅", "1号B409-微机室", "10周"],
        ]
        assert len(groups) == 1
        assert groups[0][0] == "证券投资课程设计"
        assert set(groups[0][2]) == {"1号B405-微机室", "1号B403-微机室"}

    def test_no_duplicates(self):
        rows = [["课程A", 1, 1, 2, "师", "地点甲", "1-16周"]]
        merged, groups = merge_multi_room(rows)
        assert merged == rows and groups == []
