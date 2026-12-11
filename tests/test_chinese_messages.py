import json
import re
import unittest

import requests

from core.messages import friendly_error


class ChineseMessageTests(unittest.TestCase):
    def assert_chinese_message(self, message):
        self.assertIn("运行日志", message)
        self.assertIsNone(re.search(r"[A-Za-z]", message))

    def test_timeout_message_is_chinese(self):
        message = friendly_error(requests.exceptions.Timeout(), "登录失败")

        self.assertIn("网络请求超时", message)
        self.assert_chinese_message(message)

    def test_connection_message_is_chinese(self):
        message = friendly_error(requests.exceptions.ConnectionError(), "获取课程失败")

        self.assertIn("无法连接服务器", message)
        self.assert_chinese_message(message)

    def test_json_message_is_chinese(self):
        error = json.JSONDecodeError("bad json", "{", 0)
        message = friendly_error(error, "解析数据失败")

        self.assertIn("服务器返回的数据格式异常", message)
        self.assert_chinese_message(message)

    def test_unknown_error_message_is_chinese(self):
        message = friendly_error(RuntimeError("internal error"), "任务失败")

        self.assertIn("程序内部发生异常", message)
        self.assert_chinese_message(message)


if __name__ == "__main__":
    unittest.main()
