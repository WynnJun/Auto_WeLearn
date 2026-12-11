import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5.QtWidgets import QApplication

from core.account_manager import AccountManager
from ui.main_window import WeLearnUI


class GuiPersistenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_saved_account_is_visible_when_main_window_starts(self):
        old_appdata = os.environ.get("APPDATA")
        with tempfile.TemporaryDirectory() as temp_dir:
            os.environ["APPDATA"] = temp_dir
            try:
                first_manager = AccountManager()
                self.assertTrue(first_manager.add_account("demo", "secret"))

                window = WeLearnUI()

                self.assertEqual(window.account_view.account_manager.get_account_count(), 1)
                self.assertEqual(window.account_view.account_table.rowCount(), 1)
                self.assertEqual(
                    window.account_view.account_table.item(0, 0).text(),
                    "demo",
                )
                window.deleteLater()
                self.app.processEvents()
            finally:
                if old_appdata is None:
                    os.environ.pop("APPDATA", None)
                else:
                    os.environ["APPDATA"] = old_appdata


if __name__ == "__main__":
    unittest.main()
