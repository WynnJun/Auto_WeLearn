import logging
import tempfile
import unittest
from pathlib import Path

from core.logging_config import configure_logging, shutdown_logging


class LoggingConfigTests(unittest.TestCase):
    def setUp(self):
        shutdown_logging()
        self.temp_dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        shutdown_logging()
        self.temp_dir.cleanup()

    def test_messages_are_written_to_file(self):
        log_path = configure_logging(Path(self.temp_dir.name))
        logger = logging.getLogger("test")
        chinese_message = "中文日志写入测试：编码正常"

        logger.warning(chinese_message)
        for handler in logging.getLogger().handlers:
            handler.flush()

        self.assertTrue(log_path.exists())
        raw_content = log_path.read_bytes()
        self.assertIn(chinese_message, raw_content.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
