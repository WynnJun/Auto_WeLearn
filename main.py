import sys
import traceback
import logging
import threading

from PyQt5.QtCore import QtMsgType, qInstallMessageHandler
from PyQt5.QtWidgets import QApplication, QMessageBox

from core.logging_config import configure_logging


logger = logging.getLogger(__name__)


def exception_hook(exctype, value, tb):
    """记录未捕获异常，并在 GUI 可用时显示错误对话框。"""
    error_msg = ''.join(traceback.format_exception(exctype, value, tb))
    logger.critical("Unhandled exception", exc_info=(exctype, value, tb))

    if threading.current_thread() is not threading.main_thread():
        return

    if QApplication.instance() is None:
        return

    try:
        msg_box = QMessageBox()
        msg_box.setIcon(QMessageBox.Icon.Critical)
        msg_box.setWindowTitle("程序错误")
        msg_box.setText("程序发生错误，详情已写入日志。")
        msg_box.setDetailedText(error_msg)
        msg_box.exec_()
    except Exception:
        logger.exception("Unable to display the unhandled exception dialog")


def thread_exception_hook(args):
    """记录普通 Python 线程中的未捕获异常。"""
    logger.critical(
        "Unhandled exception in thread %s",
        args.thread.name if args.thread else "unknown",
        exc_info=(args.exc_type, args.exc_value, args.exc_traceback),
    )


def qt_message_handler(message_type, context, message):
    """将 Qt 自身产生的消息写入同一个日志文件。"""
    if message_type == QtMsgType.QtDebugMsg:
        logger.debug("Qt: %s", message)
    elif message_type == QtMsgType.QtInfoMsg:
        logger.info("Qt: %s", message)
    elif message_type == QtMsgType.QtWarningMsg:
        logger.warning("Qt: %s", message)
    else:
        logger.critical("Qt: %s", message)


def main():
    log_path = configure_logging()
    logger.info("Application starting; log file: %s", log_path)

    sys.excepthook = exception_hook
    threading.excepthook = thread_exception_hook
    qInstallMessageHandler(qt_message_handler)

    from ui.main_window import WeLearnUI

    app = QApplication(sys.argv)
    app.setApplicationName("Auto_WeLearn")
    app.aboutToQuit.connect(lambda: logger.info("Application shutting down"))
    window = WeLearnUI()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
