import unittest

from core.course_tools import (
    completion_label,
    extract_course_duration,
    format_duration,
    is_course_complete,
)


class CourseToolsTests(unittest.TestCase):
    def test_completion_state_from_platform_values(self):
        self.assertTrue(is_course_complete({"iscomplete": "已完成"}))
        self.assertFalse(is_course_complete({"iscomplete": "未完成"}))
        self.assertIsNone(is_course_complete({}))
        self.assertEqual(completion_label({"iscomplete": "已完成"}), "已完成")

    def test_clock_duration_is_parsed(self):
        seconds, from_platform = extract_course_duration(
            {"timelitsec": "00:30:00"}
        )

        self.assertTrue(from_platform)
        self.assertEqual(seconds, 1800)

    def test_numeric_duration_is_parsed(self):
        seconds, from_platform = extract_course_duration({"duration": 962})

        self.assertTrue(from_platform)
        self.assertEqual(seconds, 962)

    def test_missing_duration_uses_default(self):
        seconds, from_platform = extract_course_duration({}, default_seconds=420)

        self.assertFalse(from_platform)
        self.assertEqual(seconds, 420)

    def test_duration_is_formatted_in_chinese(self):
        self.assertEqual(format_duration(962), "16 分 2 秒")
        self.assertEqual(format_duration(3723), "1 小时 2 分 3 秒")


if __name__ == "__main__":
    unittest.main()
