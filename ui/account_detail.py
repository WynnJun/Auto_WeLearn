"""
账号详情对话框
用于单个账号的精细化管理：手动选课、单独执行、查看日志
"""
import logging

from PyQt5.QtCore import QSettings, Qt, QTimer, pyqtSignal
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGroupBox, QPushButton,
    QListWidget, QListWidgetItem, QLabel, QTextEdit, QMessageBox,
    QComboBox, QSpinBox, QSplitter, QWidget, QProgressBar,
    QDialogButtonBox, QGridLayout, QSizePolicy
)
from PyQt5.QtGui import QFontDatabase
from core.api import WeLearnClient
from core.account_manager import Account
from core.course_tools import format_duration, is_course_complete
from ui.targeted_completion import TargetedCompletionWindow
from ui.workers import (
    LoginThread,
    CourseThread,
    UnitsThread,
    TimeStudyThread,
    StudyThread,
    TargetedInspectThread,
    TargetedStudyThread,
)


logger = logging.getLogger(__name__)


class AccuracyRangeDialog(QDialog):
    """随机正确率范围设置对话框"""

    def __init__(self, min_value=70, max_value=100, parent=None):
        super().__init__(parent)
        self.setWindowTitle("设置随机正确率")
        self.setModal(True)

        layout = QVBoxLayout(self)
        input_layout = QGridLayout()

        input_layout.addWidget(QLabel("最小正确率:"), 0, 0)
        self.min_accuracy = QSpinBox()
        self.min_accuracy.setRange(0, 100)
        self.min_accuracy.setValue(min_value)
        self.min_accuracy.setSuffix("%")
        input_layout.addWidget(self.min_accuracy, 0, 1)

        input_layout.addWidget(QLabel("最大正确率:"), 1, 0)
        self.max_accuracy = QSpinBox()
        self.max_accuracy.setRange(0, 100)
        self.max_accuracy.setValue(max_value)
        self.max_accuracy.setSuffix("%")
        input_layout.addWidget(self.max_accuracy, 1, 1)

        self.max_accuracy.setMinimum(self.min_accuracy.value())
        self.min_accuracy.valueChanged.connect(self.max_accuracy.setMinimum)
        self.max_accuracy.valueChanged.connect(self.min_accuracy.setMaximum)

        layout.addLayout(input_layout)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_values(self):
        return self.min_accuracy.value(), self.max_accuracy.value()


class AccountDetailDialog(QDialog):
    """
    账号详情对话框
    提供单个账号的完整控制：登录、选课、参数设置、执行任务
    """
    
    # 信号：状态更新（用于通知主界面刷新）
    status_updated = pyqtSignal(str, str, str)  # username, status, progress
    
    def __init__(self, account: Account, parent=None, persist_layout=True):
        super().__init__(parent)
        self.account = account
        self.client = WeLearnClient()  # 每个账号独立的会话
        self._layout_settings = (
            QSettings("Auto_WeLearn", "AccountDetailLayoutV2")
            if persist_layout
            else None
        )
        self._log_panel_sizes = [720, 320]
        
        # 状态数据
        self.is_logged_in = False
        self.courses = []
        self.current_course = None
        self.current_units = []
        self.uid = ""
        self.classid = ""
        
        # 线程
        self.login_thread = None
        self.course_thread = None
        self.units_thread = None
        self.targeted_inspect_thread = None
        self.study_thread = None  # 刷作业/刷时长通用
        self.targeted_window = None
        self.targeted_widget = None
        self._stop_requested = False
        self._close_when_workers_stopped = False
        self._active_mode = ""
        self._targeted_total = 0
        
        self.init_ui()
        self.setWindowTitle(f"账号管理 - {account.nickname or account.username}")
        self.setMinimumSize(920, 620)
        self.resize(1180, 760)
        self._restore_layout_state()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # ========== 账号信息 ==========
        info_layout = QHBoxLayout()
        info_layout.addWidget(QLabel(f"<b>用户名:</b> {self.account.username}"))
        info_layout.addWidget(QLabel(f"<b>昵称:</b> {self.account.nickname or '无'}"))
        self.status_label = QLabel(f"<b>状态:</b> {self.account.status}")
        info_layout.addWidget(self.status_label)
        info_layout.addStretch()

        self.log_toggle_btn = QPushButton("收起日志")
        self.log_toggle_btn.setCheckable(True)
        self.log_toggle_btn.clicked.connect(self.toggle_log_panel)
        info_layout.addWidget(self.log_toggle_btn)
        
        self.login_btn = QPushButton("登录")
        self.login_btn.clicked.connect(self.do_login)
        info_layout.addWidget(self.login_btn)
        
        layout.addLayout(info_layout)
        
        # ========== 主分割器：功能工作区 + 可收起日志 ==========
        self.main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.main_splitter.setObjectName("account_detail_main_splitter")
        self.main_splitter.setHandleWidth(8)
        self.main_splitter.setOpaqueResize(True)
        self.main_splitter.setChildrenCollapsible(True)
        self.main_splitter.setStretchFactor(0, 3)
        self.main_splitter.setStretchFactor(1, 2)
        splitter_style = """
            QSplitter::handle {
                background: #d7dee8;
                border-radius: 3px;
            }
            QSplitter::handle:hover {
                background: #5f9ed6;
            }
        """
        self.main_splitter.setStyleSheet(splitter_style)
        
        # 左侧：课程和设置
        left_widget = QWidget()
        left_widget.setMinimumWidth(420)
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)

        self.left_splitter = QSplitter(Qt.Orientation.Vertical)
        self.left_splitter.setObjectName("account_detail_left_splitter")
        self.left_splitter.setHandleWidth(8)
        self.left_splitter.setOpaqueResize(True)
        self.left_splitter.setChildrenCollapsible(False)
        self.left_splitter.setStyleSheet(splitter_style)
        
        # 课程列表
        course_group = QGroupBox("课程列表")
        course_layout = QVBoxLayout(course_group)
        
        self.refresh_courses_btn = QPushButton("刷新课程")
        self.refresh_courses_btn.setEnabled(False)
        self.refresh_courses_btn.clicked.connect(self.refresh_courses)
        course_layout.addWidget(self.refresh_courses_btn)
        
        self.courses_list = QListWidget()
        self.courses_list.itemClicked.connect(self.on_course_selected)
        course_layout.addWidget(self.courses_list)

        self.left_splitter.addWidget(course_group)

        settings_panel = QWidget()
        settings_panel_layout = QVBoxLayout(settings_panel)
        settings_panel_layout.setContentsMargins(0, 0, 0, 0)
        settings_panel_layout.setSpacing(6)
        
        # 任务设置
        settings_group = QGroupBox("任务设置")
        settings_group.setSizePolicy(
            QSizePolicy.Policy.Preferred,
            QSizePolicy.Policy.Maximum,
        )
        settings_layout = QVBoxLayout(settings_group)
        
        # 当前选中课程
        course_info_layout = QHBoxLayout()
        course_info_layout.addWidget(QLabel("目标课程:"))
        self.current_course_label = QLabel("未选择")
        self.current_course_label.setStyleSheet("color: #666; font-style: italic;")
        course_info_layout.addWidget(self.current_course_label)
        course_info_layout.addStretch()
        settings_layout.addLayout(course_info_layout)
        
        # 单元选择（复选框列表）
        unit_group = QGroupBox("选择单元")
        unit_group_layout = QVBoxLayout(unit_group)
        
        # 全选/取消全选按钮
        select_btn_layout = QHBoxLayout()
        self.select_all_btn = QPushButton("全选")
        self.select_none_btn = QPushButton("取消全选")
        self.select_all_btn.clicked.connect(self.select_all_units)
        self.select_none_btn.clicked.connect(self.select_none_units)
        select_btn_layout.addWidget(self.select_all_btn)
        select_btn_layout.addWidget(self.select_none_btn)
        select_btn_layout.addStretch()
        unit_group_layout.addLayout(select_btn_layout)
        
        # 单元列表
        self.unit_list = QListWidget()
        self.unit_list.setMinimumHeight(70)
        self.unit_list.setMaximumHeight(150)
        unit_group_layout.addWidget(self.unit_list)
        
        settings_layout.addWidget(unit_group)
        
        # === 模式选择 ===
        mode_layout = QHBoxLayout()
        mode_layout.addWidget(QLabel("模式:"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["刷作业", "刷时长", "专项完成"])
        self.mode_combo.currentTextChanged.connect(self.on_mode_changed)
        mode_layout.addWidget(self.mode_combo)
        mode_layout.addStretch()
        settings_layout.addLayout(mode_layout)
        
        # === 刷作业设置 ===
        self.homework_widget = QWidget()
        homework_layout = QHBoxLayout(self.homework_widget)
        homework_layout.setContentsMargins(0, 0, 0, 0)
        homework_layout.addWidget(QLabel("正确率设置:"))
        self.accuracy_mode_combo = QComboBox()
        self.accuracy_mode_combo.addItems(["固定正确率", "随机正确率"])
        self.accuracy_mode_combo.currentTextChanged.connect(
            self.on_accuracy_mode_changed
        )
        homework_layout.addWidget(self.accuracy_mode_combo)

        self.fixed_accuracy_spin = QSpinBox()
        self.fixed_accuracy_spin.setRange(0, 100)
        self.fixed_accuracy_spin.setValue(100)
        self.fixed_accuracy_spin.setSuffix("%")
        homework_layout.addWidget(self.fixed_accuracy_spin)

        self.random_accuracy_range = (70, 100)
        self.random_accuracy_btn = QPushButton("设置随机范围")
        self.random_accuracy_btn.clicked.connect(self.set_random_accuracy)
        self.random_accuracy_btn.hide()
        homework_layout.addWidget(self.random_accuracy_btn)

        self.random_accuracy_label = QLabel("70%-100%")
        self.random_accuracy_label.hide()
        homework_layout.addWidget(self.random_accuracy_label)
        homework_layout.addStretch()
        settings_layout.addWidget(self.homework_widget)
        
        # === 刷时长设置 ===
        self.time_widget = QWidget()
        time_layout = QVBoxLayout(self.time_widget)
        time_layout.setContentsMargins(0, 0, 0, 0)
        
        # 第一行：单元总时长
        time_row1 = QHBoxLayout()
        time_row1.addWidget(QLabel("单元时长:"))
        self.time_spin = QSpinBox()
        self.time_spin.setRange(1, 300)
        self.time_spin.setValue(60)
        self.time_spin.setSuffix(" 分钟")
        self.time_spin.setToolTip("每个单元的总学习时长")
        time_row1.addWidget(self.time_spin)
        time_row1.addWidget(QLabel("  随机扰动:"))
        self.time_random_spin = QSpinBox()
        self.time_random_spin.setRange(0, 30)
        self.time_random_spin.setValue(5)
        self.time_random_spin.setSuffix(" 分钟")
        self.time_random_spin.setToolTip("随机增减范围，如设5则实际时长为 55~65 分钟")
        time_row1.addWidget(self.time_random_spin)
        time_row1.addStretch()
        time_layout.addLayout(time_row1)
        
        # 第二行：并发数
        time_row2 = QHBoxLayout()
        time_row2.addWidget(QLabel("并发数:"))
        self.concurrent_spin = QSpinBox()
        self.concurrent_spin.setRange(1, 100)
        self.concurrent_spin.setValue(10)
        self.concurrent_spin.setToolTip("同时刷多少个课程，越高刷得越快")
        time_row2.addWidget(self.concurrent_spin)
        time_row2.addStretch()
        time_layout.addLayout(time_row2)
        
        settings_layout.addWidget(self.time_widget)
        self.time_widget.hide()  # 默认显示刷作业

        self.open_targeted_btn = QPushButton("打开专项完成窗口")
        self.open_targeted_btn.clicked.connect(self.open_targeted_window)
        settings_layout.addWidget(self.open_targeted_btn)
        self.open_targeted_btn.hide()

        settings_panel_layout.addWidget(settings_group)

        # 主窗口控制区（专项完成使用独立窗口控制）
        self.control_widget = QWidget()
        control_widget_layout = QVBoxLayout(self.control_widget)
        control_widget_layout.setContentsMargins(0, 0, 0, 0)
        control_widget_layout.setSpacing(6)

        control_layout = QHBoxLayout()
        self.start_btn = QPushButton("开始刷作业")
        self.start_btn.setEnabled(False)
        self.start_btn.clicked.connect(self.start_study)
        self.stop_btn = QPushButton("停止")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_study)
        control_layout.addWidget(self.start_btn)
        control_layout.addWidget(self.stop_btn)
        control_widget_layout.addLayout(control_layout)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        control_widget_layout.addWidget(self.progress_bar)
        settings_panel_layout.addWidget(self.control_widget)
        settings_panel_layout.addStretch(1)
        
        self.left_splitter.addWidget(settings_panel)
        self.left_splitter.setStretchFactor(0, 0)
        self.left_splitter.setStretchFactor(1, 1)
        self.left_splitter.setSizes([140, 580])
        left_layout.addWidget(self.left_splitter)
        self.main_splitter.addWidget(left_widget)
        
        # 右侧：日志
        self.log_panel = QWidget()
        self.log_panel.setMinimumWidth(220)
        right_layout = QVBoxLayout(self.log_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        
        log_group = QGroupBox("运行日志")
        log_layout = QVBoxLayout(log_group)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setAcceptRichText(False)
        self.log_text.setPlaceholderText("运行日志将在这里实时显示")
        log_font = QFontDatabase.systemFont(QFontDatabase.GeneralFont)
        available_fonts = set(QFontDatabase().families())
        for family in (
            "Microsoft YaHei UI",
            "Microsoft YaHei",
            "Noto Sans CJK SC",
            "Source Han Sans SC",
            "PingFang SC",
            "WenQuanYi Micro Hei",
        ):
            if family in available_fonts:
                log_font.setFamily(family)
                break
        log_font.setPointSize(12)
        self.log_text.setFont(log_font)
        log_layout.addWidget(self.log_text)
        
        clear_log_btn = QPushButton("清空日志")
        clear_log_btn.clicked.connect(lambda: self.log_text.clear())
        log_layout.addWidget(clear_log_btn)
        
        right_layout.addWidget(log_group)
        self.main_splitter.addWidget(self.log_panel)
        
        self.main_splitter.setSizes([760, 320])
        layout.addWidget(self.main_splitter)

    def _restore_layout_state(self):
        if not self._layout_settings:
            return

        geometry = self._layout_settings.value("geometry")
        if geometry and self.restoreGeometry(geometry):
            pass

        main_state = self._layout_settings.value("main_splitter")
        if main_state:
            self.main_splitter.restoreState(main_state)

        left_state = self._layout_settings.value("left_splitter")
        if left_state:
            self.left_splitter.restoreState(left_state)

        collapsed = self._layout_settings.value(
            "log_collapsed",
            False,
            type=bool,
        )
        if collapsed:
            QTimer.singleShot(0, lambda: self.toggle_log_panel(True))

    def _save_layout_state(self):
        if not self._layout_settings:
            return
        self._layout_settings.setValue("geometry", self.saveGeometry())
        self._layout_settings.setValue(
            "main_splitter",
            self.main_splitter.saveState(),
        )
        self._layout_settings.setValue(
            "left_splitter",
            self.left_splitter.saveState(),
        )
        self._layout_settings.setValue(
            "log_collapsed",
            self.log_toggle_btn.isChecked(),
        )

    def toggle_log_panel(self, collapsed: bool):
        """Collapse or restore the runtime log panel."""
        if collapsed:
            sizes = self.main_splitter.sizes()
            if len(sizes) == 2 and sizes[1] > 0:
                self._log_panel_sizes = sizes
            self.log_panel.hide()
            self.log_toggle_btn.setChecked(True)
            self.log_toggle_btn.setText("显示日志")
            self.log_toggle_btn.setToolTip("重新展开右侧运行日志")
        else:
            self.log_panel.show()
            self.log_toggle_btn.setChecked(False)
            self.log_toggle_btn.setText("收起日志")
            self.log_toggle_btn.setToolTip("收起右侧日志，扩大操作区域")
            self.main_splitter.setSizes(self._log_panel_sizes)
    
    def log(self, message: str):
        """添加日志"""
        text = str(message)
        logger.info("[%s] %s", self.account.username, text)
        self.log_text.append(text)
        self.log_text.verticalScrollBar().setValue(
            self.log_text.verticalScrollBar().maximum()
        )

    def _active_workers(self):
        workers = (
            self.login_thread,
            self.course_thread,
            self.units_thread,
            self.targeted_inspect_thread,
            self.study_thread,
        )
        return [worker for worker in workers if worker and worker.isRunning()]

    def has_running_workers(self) -> bool:
        return bool(self._active_workers())

    def request_shutdown(self):
        """Request a safe shutdown without terminating worker threads."""
        self._close_when_workers_stopped = True
        if self.study_thread and self.study_thread.isRunning():
            self._stop_requested = True
            self.study_thread.stop()
            self.log("正在安全停止后台任务，请稍候...")
        if (
            self.targeted_inspect_thread
            and self.targeted_inspect_thread.isRunning()
        ):
            self.targeted_inspect_thread.requestInterruption()

    def _on_worker_finished(self):
        if self._close_when_workers_stopped and not self.has_running_workers():
            self._close_when_workers_stopped = False
            self.close()
    
    def update_status(self, status: str, progress: str = ""):
        """更新状态并通知主界面"""
        self.account.status = status
        self.account.progress = progress
        self.status_label.setText(f"<b>状态:</b> {status}")
        self.status_updated.emit(self.account.username, status, progress)
    
    def do_login(self):
        """执行登录"""
        self.login_btn.setEnabled(False)
        self.login_btn.setText("登录中...")
        self.log("正在登录...")
        self.update_status("登录中")
        
        self.login_thread = LoginThread(self.client, self.account.username, self.account.password)
        self.login_thread.login_result.connect(self.on_login_result)
        self.login_thread.finished.connect(self._on_worker_finished)
        self.login_thread.start()
    
    def on_login_result(self, success: bool, message: str):
        """登录结果回调"""
        if self._close_when_workers_stopped:
            return
        self.login_btn.setEnabled(True)
        
        if success:
            self.is_logged_in = True
            self.login_btn.setText("已登录")
            self.login_btn.setEnabled(False)
            self.refresh_courses_btn.setEnabled(True)
            self.log("登录成功")
            self.update_status("已登录")
            # 自动刷新课程
            self.refresh_courses()
        else:
            self.login_btn.setText("登录")
            self.log(f"登录失败：{message}")
            self.update_status("登录失败", message)
            QMessageBox.warning(self, "登录失败", message)
    
    def refresh_courses(self):
        """刷新课程列表"""
        self.refresh_courses_btn.setEnabled(False)
        self.refresh_courses_btn.setText("获取中...")
        self.log("正在获取课程列表...")
        
        self.course_thread = CourseThread(self.client)
        self.course_thread.course_result.connect(self.on_courses_result)
        self.course_thread.finished.connect(self._on_worker_finished)
        self.course_thread.start()
    
    def on_courses_result(self, success: bool, courses: list, message: str):
        """课程列表结果回调"""
        if self._close_when_workers_stopped:
            return
        self.refresh_courses_btn.setEnabled(True)
        self.refresh_courses_btn.setText("刷新课程")
        
        if success:
            self.courses = courses
            self.courses_list.clear()
            for course in courses:
                item = QListWidgetItem(f"{course['name']}（进度：{course['per']}%）")
                item.setData(Qt.ItemDataRole.UserRole, course)
                self.courses_list.addItem(item)
            self.log(f"获取到 {len(courses)} 门课程")
        else:
            self.log(f"获取课程失败：{message}")
            QMessageBox.warning(self, "失败", message)
    
    def on_course_selected(self, item: QListWidgetItem):
        """选择课程"""
        course = item.data(Qt.ItemDataRole.UserRole)
        self.current_course = course
        self.current_course_label.setText(course['name'])
        self.log(f"选择课程：{course['name']}")
        
        # 获取单元信息
        self.get_units()
    
    def get_units(self):
        """获取单元信息"""
        if not self.current_course:
            return
        
        self.unit_list.clear()
        self.start_btn.setEnabled(False)
        self.log("正在获取单元信息...")
        
        self.units_thread = UnitsThread(self.client, self.current_course['cid'])
        self.units_thread.units_result.connect(self.on_units_result)
        self.units_thread.finished.connect(self._on_worker_finished)
        self.units_thread.start()
    
    def on_units_result(self, success: bool, units_data: list, message: str):
        """单元信息结果回调"""
        if success and units_data:
            data = units_data[0]
            self.uid = data['uid']
            self.classid = data['classid']
            self.current_units = data['units']
            
            # 填充复选框列表
            self.unit_list.clear()
            for i, unit in enumerate(self.current_units):
                unit_name = unit.get('name', f'单元 {i+1}')
                item = QListWidgetItem(f"单元 {i+1}: {unit_name}")
                item.setCheckState(Qt.CheckState.Checked)  # 默认全选
                item.setData(Qt.ItemDataRole.UserRole, i)  # 存储索引
                self.unit_list.addItem(item)
            
            if self.mode_combo.currentText() == "专项完成":
                self.start_btn.setEnabled(False)
                QTimer.singleShot(0, self.inspect_targeted_courses)
            else:
                self.start_btn.setEnabled(True)
            self.log(f"获取到 {len(self.current_units)} 个单元")
        else:
            self.log(f"获取单元失败：{message}")
    
    def select_all_units(self):
        """全选单元"""
        for i in range(self.unit_list.count()):
            self.unit_list.item(i).setCheckState(Qt.CheckState.Checked)
    
    def select_none_units(self):
        """取消全选单元"""
        for i in range(self.unit_list.count()):
            self.unit_list.item(i).setCheckState(Qt.CheckState.Unchecked)

    def ensure_targeted_window(self):
        if self.targeted_window is None:
            self.targeted_window = TargetedCompletionWindow(
                self,
                persist_layout=self._layout_settings is not None,
            )
            self.targeted_widget = self.targeted_window.panel
            self.targeted_widget.inspection_requested.connect(
                self.inspect_targeted_courses
            )
            self.targeted_widget.selection_changed.connect(
                self.update_targeted_start_button
            )
            self.targeted_window.start_requested.connect(self.start_study)
            self.targeted_window.stop_requested.connect(self.stop_study)
        return self.targeted_window

    def open_targeted_window(self):
        window = self.ensure_targeted_window()
        window.show()
        window.raise_()
        window.activateWindow()
        return window

    def inspect_targeted_courses(self):
        """Inspect selected units and load unfinished SCO details."""
        if not self.current_course:
            QMessageBox.warning(self, "警告", "请先选择课程")
            return
        if not self.is_logged_in:
            QMessageBox.warning(self, "警告", "请先登录")
            return
        if self.targeted_inspect_thread and self.targeted_inspect_thread.isRunning():
            return

        selected_units = []
        for index in range(self.unit_list.count()):
            item = self.unit_list.item(index)
            if item.checkState() != Qt.CheckState.Checked:
                continue
            unit_index = item.data(Qt.ItemDataRole.UserRole)
            unit_name = self.current_units[unit_index].get(
                "name",
                f"单元 {unit_index + 1}",
            )
            selected_units.append((unit_index, unit_name))

        if not selected_units:
            QMessageBox.warning(self, "警告", "请至少选择一个单元")
            return

        self.open_targeted_window()
        self.start_btn.setEnabled(False)
        if self.targeted_window:
            self.targeted_window.set_loading(
                f"正在检查 {len(selected_units)} 个单元中的课程..."
            )
        self.log(f"开始检查 {len(selected_units)} 个单元的未完成课程...")
        self.targeted_inspect_thread = TargetedInspectThread(
            self.client,
            self.current_course["cid"],
            self.uid,
            self.classid,
            selected_units,
            max_concurrent=8,
        )
        self.targeted_inspect_thread.inspection_progress.connect(
            self.on_targeted_inspection_progress
        )
        self.targeted_inspect_thread.inspection_finished.connect(
            self.on_targeted_inspection_finished
        )
        self.targeted_inspect_thread.finished.connect(self._on_worker_finished)
        self.targeted_inspect_thread.start()

    def on_targeted_inspection_progress(self, message):
        self.log(message)

    def on_targeted_inspection_finished(self, success, courses, message):
        if self._close_when_workers_stopped:
            return
        if not success:
            error = message or "没有找到可完成的课程"
            if self.targeted_window:
                self.targeted_window.set_inspection_failed(f"检查失败：{error}")
            self.log(f"检查未完成课程失败：{error}")
            return

        inspection_warning = message
        if message:
            error_parts = [part for part in message.split("；") if part]
            if len(error_parts) > 5:
                inspection_warning = (
                    f"{len(error_parts)} 门课程详情获取不完整，"
                    "已使用默认 10 分钟计划时长；将鼠标移到时长框可查看原因"
                )
        if self.targeted_window:
            self.targeted_window.populate(
                courses,
                inspection_warning=inspection_warning,
            )
        incomplete_count = sum(
            1 for course in courses if is_course_complete(course) is not True
        )
        self.log(
            f"检查完成：共 {len(courses)} 门课程，未完成 {incomplete_count} 门"
        )
        if inspection_warning:
            self.log(f"检查提示：{inspection_warning}")
        self.update_targeted_start_button()

    def update_targeted_start_button(self):
        if self.mode_combo.currentText() != "专项完成":
            return
        selected_count = len(self.targeted_widget.selected_courses())
        study_running = bool(
            self.study_thread and self.study_thread.isRunning()
        )
        if self.targeted_window:
            self.targeted_window.update_start_button(
                selected_count > 0 and not study_running
            )
    
    def on_mode_changed(self, mode: str):
        """模式切换"""
        if mode == "刷作业":
            self.homework_widget.show()
            self.time_widget.hide()
            self.open_targeted_btn.hide()
            self.control_widget.show()
            if self.targeted_window:
                self.targeted_window.hide()
            self.start_btn.setText("开始刷作业")
            self.start_btn.setEnabled(bool(self.current_course and self.current_units))
        elif mode == "刷时长":
            self.homework_widget.hide()
            self.time_widget.show()
            self.open_targeted_btn.hide()
            self.control_widget.show()
            if self.targeted_window:
                self.targeted_window.hide()
            self.start_btn.setText("开始刷时长")
            self.start_btn.setEnabled(bool(self.current_course and self.current_units))
        else:
            self.homework_widget.hide()
            self.time_widget.hide()
            self.open_targeted_btn.show()
            self.control_widget.hide()
            self.open_targeted_window()
            self.start_btn.setText("开始专项完成")
            if self.current_course and self.current_units:
                QTimer.singleShot(0, self.inspect_targeted_courses)
            else:
                self.start_btn.setEnabled(False)

    def on_accuracy_mode_changed(self, mode: str):
        """切换固定正确率和随机正确率设置"""
        is_random = mode == "随机正确率"
        self.fixed_accuracy_spin.setVisible(not is_random)
        self.random_accuracy_btn.setVisible(is_random)
        self.random_accuracy_label.setVisible(is_random)

    def set_random_accuracy(self):
        """打开随机正确率设置对话框"""
        min_value, max_value = self.random_accuracy_range
        dialog = AccuracyRangeDialog(min_value, max_value, self)
        if dialog.exec_() == QDialog.DialogCode.Accepted:
            self.random_accuracy_range = dialog.get_values()
            min_value, max_value = self.random_accuracy_range
            self.random_accuracy_label.setText(f"{min_value}%-{max_value}%")

    def get_accuracy_config(self):
        """返回刷作业线程使用的正确率配置"""
        if self.accuracy_mode_combo.currentText() == "固定正确率":
            return self.fixed_accuracy_spin.value()
        return self.random_accuracy_range

    def start_study(self):
        """开始任务"""
        if not self.current_course:
            QMessageBox.warning(self, "警告", "请先选择课程")
            return
        
        # 获取选中的单元
        units_to_process = []
        for i in range(self.unit_list.count()):
            item = self.unit_list.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                units_to_process.append(item.data(Qt.ItemDataRole.UserRole))
        
        if not units_to_process:
            QMessageBox.warning(self, "警告", "请至少选择一个单元")
            return
        
        mode = self.mode_combo.currentText()
        targeted_courses = []
        if mode == "专项完成":
            targeted_courses = self.targeted_widget.selected_courses()
            if not targeted_courses:
                QMessageBox.warning(self, "警告", "请至少选择一门未完成课程")
                return

        self._stop_requested = False
        self._active_mode = mode
        self.mode_combo.setEnabled(False)
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # 不确定进度
        
        if mode == "刷作业":
            accuracy_config = self.get_accuracy_config()
            self.log(f"开始刷作业（已选 {len(units_to_process)} 个单元）...")
            self.update_status("运行中")
            
            self.study_thread = StudyThread(
                self.client,
                self.current_course['cid'],
                self.uid,
                self.classid,
                units_to_process,  # 传入单元列表
                accuracy_config,
                self.current_units
            )
        elif mode == "刷时长":
            total_minutes = self.time_spin.value()
            random_range = self.time_random_spin.value()
            concurrent = self.concurrent_spin.value()
            self.log(
                f"开始刷时长（已选 {len(units_to_process)} 个单元，"
                f"每单元 {total_minutes} 分钟，随机浮动 {random_range} 分钟，"
                f"并发数 {concurrent}）..."
            )
            self.update_status("运行中")
            
            self.study_thread = TimeStudyThread(
                self.client,
                self.current_course['cid'],
                self.uid,
                self.classid,
                units_to_process,  # 传入单元列表
                total_minutes,     # 每单元总分钟数
                random_range,      # 随机扰动分钟数
                self.current_units,
                max_concurrent=concurrent
            )
        else:
            concurrent = self.targeted_widget.concurrent_spin.value()
            if self.targeted_window:
                self.targeted_window.set_running(True)
            self._targeted_total = len(targeted_courses)
            self.progress_bar.setRange(0, self._targeted_total)
            self.progress_bar.setValue(0)
            if self.targeted_window:
                self.targeted_window.set_progress(0, self._targeted_total)
            self.log(
                f"开始专项完成：已选 {len(targeted_courses)} 门课程，"
                f"并发数 {concurrent}..."
            )
            self.update_status("运行中")
            self.study_thread = TargetedStudyThread(
                self.client,
                self.current_course["cid"],
                self.uid,
                self.classid,
                targeted_courses,
                max_concurrent=concurrent,
            )
            self.study_thread.course_started.connect(self.on_targeted_course_started)
            self.study_thread.course_finished.connect(self.on_targeted_course_finished)
            self.study_thread.progress_changed.connect(self.on_targeted_progress)
        
        self.study_thread.progress_update.connect(self.on_progress_update)
        self.study_thread.study_finished.connect(self.on_study_finished)
        self.study_thread.finished.connect(self.on_study_thread_finished)
        self.study_thread.start()
    
    def stop_study(self):
        """停止任务"""
        if self.study_thread and self.study_thread.isRunning():
            self._stop_requested = True
            self.study_thread.stop()
            self.stop_btn.setEnabled(False)
            if self.targeted_window:
                self.targeted_window.start_btn.setEnabled(False)
                self.targeted_window.stop_btn.setEnabled(False)
            self.log("正在安全停止任务，请稍候...")
            self.update_status("正在停止")
            return

        self._reset_task_controls()
        self.update_status("已停止")

    def _reset_task_controls(self):
        self.mode_combo.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.progress_bar.setVisible(False)
        if self.targeted_window:
            self.targeted_window.set_running(False)
        if self.mode_combo.currentText() == "专项完成":
            self.update_targeted_start_button()
        else:
            self.start_btn.setEnabled(True)

    def on_study_thread_finished(self):
        if self._stop_requested:
            self._stop_requested = False
            self._reset_task_controls()
            self.log("任务已停止")
            self.update_status("已停止")
        self._on_worker_finished()
    
    def on_progress_update(self, status: str, message: str):
        """进度更新回调"""
        self.log(message)
        progress_labels = {
            "start": "开始处理",
            "finish": "处理完成",
            "error": "处理异常",
            "skip": "已跳过",
            "completed": "已经完成",
            "unit_start": "开始处理单元",
            "unit_finish": "单元处理完成",
            "info": "运行信息",
        }
        self.update_status("运行中", progress_labels.get(status, "正在运行"))

    def on_targeted_course_started(self, course: dict):
        self.targeted_widget.mark_started(course)
        self.log(
            f"[开始] {course.get('location', course.get('id', '未知课程'))}，"
            f"计划完成 {format_duration(int(course.get('duration_seconds', 0)))}"
        )

    def on_targeted_course_finished(self, result: dict):
        self.targeted_widget.mark_finished(result)

    def on_targeted_progress(self, completed: int, total: int):
        self._targeted_total = total
        self.progress_bar.setRange(0, total)
        self.progress_bar.setValue(completed)
        if self.targeted_window:
            self.targeted_window.set_progress(completed, total)
    
    def on_study_finished(self, result: dict):
        """任务完成回调"""
        if self._stop_requested:
            return

        self._reset_task_controls()

        if self._active_mode == "专项完成":
            success_count = result.get("success", 0)
            failure_count = result.get("failed", 0)
            total = result.get("total", success_count + failure_count)
            self.log(
                f"专项完成结束：共 {total} 门，平台确认成功 {success_count} 门，"
                f"失败 {failure_count} 门"
            )
            self.update_status("已完成" if failure_count == 0 else "部分失败")
            if failure_count:
                QMessageBox.warning(
                    self.targeted_window or self,
                    "专项完成结束",
                    f"平台确认成功 {success_count} 门，失败 {failure_count} 门。",
                )
            else:
                QMessageBox.information(
                    self.targeted_window or self,
                    "专项完成",
                    f"所选 {success_count} 门课程均已被平台确认完成。",
                )
        elif self._active_mode == "刷作业":
            msg = (
                f"提交方式一：成功 {result.get('way1_succeed', 0)} 个，"
                f"失败 {result.get('way1_failed', 0)} 个\n"
                f"提交方式二：成功 {result.get('way2_succeed', 0)} 个，"
                f"失败 {result.get('way2_failed', 0)} 个"
            )
            self.log(f"刷作业完成！\n{msg}")
            self.update_status("已完成")
            QMessageBox.information(self, "完成", "任务已完成！")
        else:
            self.log("刷时长完成！")
            self.update_status("已完成")
            QMessageBox.information(self, "完成", "任务已完成！")
    
    def closeEvent(self, event):
        """关闭窗口时清理线程"""
        self._save_layout_state()
        if self.has_running_workers():
            self.request_shutdown()
            self.update_status("正在停止")
            event.ignore()
            return
        if self.targeted_window:
            self.targeted_window.force_close()
        event.accept()
