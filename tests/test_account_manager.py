import json
import tempfile
import unittest
from pathlib import Path

from core.account_manager import AccountManager


class AccountManagerPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.storage_path = Path(self.temp_dir.name) / "accounts.json"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_accounts_are_saved_and_loaded(self):
        manager = AccountManager(self.storage_path)

        self.assertTrue(manager.add_account("demo", "secret", "测试账号"))

        reloaded = AccountManager(self.storage_path)
        self.assertEqual(reloaded.get_account_count(), 1)
        account = reloaded.get_account("demo")
        self.assertIsNotNone(account)
        self.assertEqual(account.password, "secret")
        self.assertEqual(account.nickname, "测试账号")

    def test_removed_account_stays_removed_after_reload(self):
        manager = AccountManager(self.storage_path)
        manager.add_account("demo", "secret")

        self.assertTrue(manager.remove_account("demo"))

        reloaded = AccountManager(self.storage_path)
        self.assertEqual(reloaded.get_account_count(), 0)

    def test_invalid_account_file_is_reported_without_overwriting(self):
        self.storage_path.write_text("{invalid json", encoding="utf-8")

        manager = AccountManager(self.storage_path)

        self.assertIn("读取账号文件失败", manager.last_error)
        self.assertEqual(
            self.storage_path.read_text(encoding="utf-8"),
            "{invalid json",
        )

    def test_saved_file_has_versioned_structure(self):
        manager = AccountManager(self.storage_path)
        manager.add_account("demo", "secret")

        payload = json.loads(self.storage_path.read_text(encoding="utf-8"))

        self.assertEqual(payload["version"], 1)
        self.assertEqual(payload["accounts"][0]["username"], "demo")


if __name__ == "__main__":
    unittest.main()
