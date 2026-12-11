import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5.QtWidgets import QApplication

from ui.targeted_completion import TargetedCompletionPanel


class TargetedCompletionPanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.panel = TargetedCompletionPanel()

    def tearDown(self):
        self.panel.close()

    def test_populate_and_select_remaining_courses(self):
        courses = [
            {
                "id": "m-1-1-9",
                "unit_index": 0,
                "unit_name": "第一单元",
                "location": "第一单元 > 未完成课程",
                "iscomplete": "未完成",
                "used_seconds": 838,
                "required_seconds": 1800,
                "remaining_seconds": 962,
            },
            {
                "id": "m-1-1-8",
                "unit_index": 0,
                "unit_name": "第一单元",
                "location": "第一单元 > 已完成课程",
                "iscomplete": "已完成",
                "used_seconds": 300,
                "required_seconds": 300,
                "remaining_seconds": 0,
            },
        ]

        self.panel.populate(courses)
        self.assertIn("未完成 1 门", self.panel.summary_label.text())
        self.assertEqual(self.panel.selected_courses(), [])

        self.panel.select_all_incomplete()
        selected = self.panel.selected_courses()

        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0]["id"], "m-1-1-9")
        self.assertEqual(selected[0]["duration_seconds"], 962)

    def test_only_incomplete_filter_hides_completed_courses(self):
        courses = [
            {
                "id": "todo",
                "unit_index": 0,
                "unit_name": "第一单元",
                "location": "待完成课程",
                "iscomplete": "未完成",
                "remaining_seconds": 100,
            },
            {
                "id": "done",
                "unit_index": 0,
                "unit_name": "第一单元",
                "location": "已完成课程",
                "iscomplete": "已完成",
                "remaining_seconds": 0,
            },
        ]
        self.panel.populate(courses)

        self.assertFalse(self.panel.table.isRowHidden(0))
        self.assertTrue(self.panel.table.isRowHidden(1))
        self.assertIn("已隐藏已完成 1 门", self.panel.summary_label.text())

        self.panel.incomplete_only_checkbox.setChecked(False)

        self.assertFalse(self.panel.table.isRowHidden(1))

    def test_completed_and_incomplete_rows_use_different_colors(self):
        courses = [
            {
                "id": "todo",
                "unit_index": 0,
                "unit_name": "第一单元",
                "location": "待完成课程",
                "iscomplete": "未完成",
                "remaining_seconds": 100,
            },
            {
                "id": "done",
                "unit_index": 0,
                "unit_name": "第一单元",
                "location": "已完成课程",
                "iscomplete": "已完成",
                "remaining_seconds": 0,
            },
        ]
        self.panel.populate(courses)
        self.panel.incomplete_only_checkbox.setChecked(False)

        todo_color = self.panel.table.item(0, 3).background().color().name()
        done_color = self.panel.table.item(1, 3).background().color().name()

        self.assertNotEqual(todo_color, done_color)
        self.assertEqual(done_color, "#e8f5e9")

    def test_course_with_missing_real_duration_is_not_selectable(self):
        course = {
            "id": "unknown-time",
            "unit_index": 0,
            "unit_name": "第一单元",
            "location": "无法读取时长的课程",
            "iscomplete": "未完成",
            "used_seconds": 838,
            "duration_detail_error": "平台未返回该课程的要求时长",
        }
        self.panel.populate([course])

        self.assertEqual(self.panel.table.item(0, 3).text(), "时长获取失败")
        self.assertEqual(self.panel.table.cellWidget(0, 5).value(), 0)
        self.assertFalse(self.panel.table.cellWidget(0, 5).isEnabled())
        self.panel.select_all_incomplete()
        self.assertEqual(self.panel.selected_courses(), [])
        self.assertIn("时长获取失败 1 门", self.panel.summary_label.text())

    def test_finish_marks_course_as_platform_confirmed(self):
        course = {
            "id": "m-1-1-9",
            "unit_index": 0,
            "unit_name": "第一单元",
            "location": "第一单元 > 课程",
            "iscomplete": "未完成",
            "remaining_seconds": 10,
        }
        self.panel.populate([course])

        self.panel.mark_finished({"course": course, "success": True})

        self.assertEqual(self.panel.table.item(0, 3).text(), "平台确认完成")
        self.assertTrue(self.panel.table.isRowHidden(0))


if __name__ == "__main__":
    unittest.main()
