import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication, QListWidgetItem

from core.account_manager import Account
import ui.account_detail as account_detail


class FakeSignal:
    def connect(self, callback):
        self.callback = callback


class FakeStudyThread:
    instances = []

    def __init__(self, *args, **kwargs):
        self.args = args
        self.kwargs = kwargs
        self.progress_update = FakeSignal()
        self.study_finished = FakeSignal()
        self.finished = FakeSignal()
        self.__class__.instances.append(self)

    def start(self):
        pass

    def isRunning(self):
        return False


class AccountDetailDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        FakeStudyThread.instances.clear()
        self.original_study_thread = account_detail.StudyThread
        account_detail.StudyThread = FakeStudyThread
        self.dialog = account_detail.AccountDetailDialog(
            Account("demo", "password"),
            persist_layout=False,
        )
        self.dialog.show()
        self.app.processEvents()

    def tearDown(self):
        self.dialog.close()
        account_detail.StudyThread = self.original_study_thread

    def test_random_accuracy_range_is_passed_to_study_thread(self):
        self.dialog.accuracy_mode_combo.setCurrentText("随机正确率")
        self.dialog.random_accuracy_range = (72, 88)
        self.dialog.random_accuracy_label.setText("72%-88%")

        self.dialog.current_course = {"cid": "course"}
        self.dialog.uid = "uid"
        self.dialog.classid = "class"
        item = QListWidgetItem("unit")
        item.setCheckState(2)
        item.setData(Qt.ItemDataRole.UserRole, 0)
        self.dialog.unit_list.addItem(item)

        self.dialog.start_study()

        self.assertEqual(len(FakeStudyThread.instances), 1)
        self.assertEqual(FakeStudyThread.instances[0].args[5], (72, 88))

    def test_random_accuracy_controls_are_hidden_in_fixed_mode(self):
        self.assertTrue(self.dialog.fixed_accuracy_spin.isVisible())
        self.assertFalse(self.dialog.random_accuracy_btn.isVisible())

        self.dialog.accuracy_mode_combo.setCurrentText("随机正确率")

        self.assertFalse(self.dialog.fixed_accuracy_spin.isVisible())
        self.assertTrue(self.dialog.random_accuracy_btn.isVisible())
        self.assertTrue(self.dialog.random_accuracy_label.isVisible())

    def test_accuracy_range_keeps_minimum_below_or_equal_to_maximum(self):
        dialog = account_detail.AccuracyRangeDialog()

        dialog.min_accuracy.setValue(85)
        self.assertEqual(dialog.max_accuracy.minimum(), 85)

        dialog.max_accuracy.setValue(80)
        self.assertEqual(dialog.max_accuracy.value(), 85)
        self.assertEqual(dialog.get_values(), (85, 85))

        dialog.close()

    def test_stop_study_requests_safe_stop(self):
        class RunningStudyThread:
            def __init__(self):
                self.stop_called = False

            def isRunning(self):
                return True

            def stop(self):
                self.stop_called = True

        running_thread = RunningStudyThread()
        self.dialog.study_thread = running_thread
        self.dialog.start_btn.setEnabled(False)
        self.dialog.stop_btn.setEnabled(True)

        self.dialog.stop_study()

        self.assertTrue(running_thread.stop_called)
        self.assertFalse(self.dialog.stop_btn.isEnabled())
        self.assertEqual(self.dialog.account.status, "正在停止")

    def test_close_is_delayed_while_worker_is_running(self):
        class RunningStudyThread:
            def __init__(self):
                self.stop_called = False

            def isRunning(self):
                return True

            def stop(self):
                self.stop_called = True

        class CloseEvent:
            def __init__(self):
                self.accepted = False
                self.ignored = False

            def accept(self):
                self.accepted = True

            def ignore(self):
                self.ignored = True

        running_thread = RunningStudyThread()
        self.dialog.study_thread = running_thread
        event = CloseEvent()

        self.dialog.closeEvent(event)

        self.assertTrue(running_thread.stop_called)
        self.assertTrue(event.ignored)
        self.assertFalse(event.accepted)

    def test_realtime_log_supports_chinese_text(self):
        chinese_message = "中文日志测试：正在处理第 1 个单元，进度正常。"

        self.dialog.log(chinese_message)

        self.assertFalse(self.dialog.log_text.acceptRichText())
        self.assertIn(chinese_message, self.dialog.log_text.toPlainText())
        self.assertTrue(self.dialog.log_text.font().family())

    def test_progress_status_is_localized(self):
        self.dialog.on_progress_update("error", "测试异常信息")

        self.assertEqual(self.dialog.account.progress, "处理异常")
        self.assertIn("测试异常信息", self.dialog.log_text.toPlainText())

    def test_targeted_completion_mode_is_available(self):
        self.dialog.mode_combo.setCurrentText("专项完成")

        self.assertTrue(self.dialog.targeted_widget.isVisible())
        self.assertEqual(self.dialog.start_btn.text(), "开始专项完成")
        self.assertFalse(self.dialog.start_btn.isEnabled())
        self.assertFalse(self.dialog.control_widget.isVisible())
        self.assertIsNotNone(self.dialog.targeted_window)
        self.assertTrue(self.dialog.targeted_window.isWindow())

    def test_targeted_window_can_hide_and_reopen(self):
        self.dialog.mode_combo.setCurrentText("专项完成")
        self.dialog.show()
        self.app.processEvents()

        self.dialog.targeted_window.close()
        self.assertFalse(self.dialog.targeted_window.isVisible())

        self.dialog.open_targeted_window()
        self.assertTrue(self.dialog.targeted_window.isVisible())

    def test_log_panel_can_be_collapsed_and_restored(self):
        self.dialog.show()
        self.app.processEvents()

        self.dialog.toggle_log_panel(True)
        self.assertFalse(self.dialog.log_panel.isVisible())
        self.assertEqual(self.dialog.log_toggle_btn.text(), "显示日志")

        self.dialog.toggle_log_panel(False)
        self.assertTrue(self.dialog.log_panel.isVisible())
        self.assertEqual(self.dialog.log_toggle_btn.text(), "收起日志")

    def test_layout_has_horizontal_and_vertical_splitters(self):
        self.assertEqual(
            self.dialog.main_splitter.orientation(),
            Qt.Orientation.Horizontal,
        )
        self.assertEqual(
            self.dialog.left_splitter.orientation(),
            Qt.Orientation.Vertical,
        )
        self.assertEqual(self.dialog.main_splitter.handleWidth(), 8)


if __name__ == "__main__":
    unittest.main()
