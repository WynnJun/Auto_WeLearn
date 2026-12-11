"""Targeted completion panel for selecting and finishing individual SCO items."""
from PyQt5.QtCore import QSettings, Qt, pyqtSignal
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QDialog,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.course_tools import (
    completion_label,
    extract_course_duration,
    format_duration,
    is_course_complete,
)


def course_key(course):
    return f"{course.get('unit_index', '')}:{course.get('id', '')}"


class TargetedCompletionPanel(QWidget):
    """Inspect, select, and execute individual course items."""

    inspection_requested = pyqtSignal()
    selection_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._rows = {}
        self._running = False
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        toolbar = QHBoxLayout()
        self.refresh_btn = QPushButton("检查未完成课程")
        self.refresh_btn.clicked.connect(self.inspection_requested.emit)
        self.select_all_btn = QPushButton("全选未完成")
        self.select_all_btn.clicked.connect(self.select_all_incomplete)
        self.select_none_btn = QPushButton("取消选择")
        self.select_none_btn.clicked.connect(self.select_none)
        toolbar.addWidget(self.refresh_btn)
        toolbar.addWidget(self.select_all_btn)
        toolbar.addWidget(self.select_none_btn)
        self.incomplete_only_checkbox = QCheckBox("只显示未完成")
        self.incomplete_only_checkbox.setChecked(True)
        self.incomplete_only_checkbox.setToolTip(
            "开启后隐藏已完成课程，只保留未完成和检查状态未知的课程"
        )
        self.incomplete_only_checkbox.stateChanged.connect(self._apply_filter)
        toolbar.addWidget(self.incomplete_only_checkbox)
        toolbar.addStretch()
        layout.addLayout(toolbar)

        self.summary_label = QLabel("请选择单元，然后检查未完成课程。")
        self.summary_label.setWordWrap(True)
        layout.addWidget(self.summary_label)

        self.progress_label = QLabel("进度：尚未开始")
        layout.addWidget(self.progress_label)

        table_group = QGroupBox("未完成课程")
        table_layout = QVBoxLayout(table_group)
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(
            ["选择", "单元", "课程", "状态", "已学时长", "计划完成时长"]
        )
        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        self.table.itemChanged.connect(self._on_item_changed)
        table_layout.addWidget(self.table)
        layout.addWidget(table_group)

        concurrency_layout = QHBoxLayout()
        concurrency_layout.addWidget(QLabel("同时完成课程数："))
        self.concurrent_spin = QSpinBox()
        self.concurrent_spin.setRange(1, 20)
        self.concurrent_spin.setValue(5)
        self.concurrent_spin.setToolTip("不建议设置过高，以免平台拒绝并发请求")
        concurrency_layout.addWidget(self.concurrent_spin)
        concurrency_layout.addStretch()
        layout.addLayout(concurrency_layout)

    def set_loading(self, message="正在检查课程..."):
        self.summary_label.setText(message)
        self.progress_label.setText("进度：正在检查")
        self.refresh_btn.setEnabled(False)
        self.select_all_btn.setEnabled(False)
        self.select_none_btn.setEnabled(False)
        self.table.setRowCount(0)
        self._rows.clear()
        self.selection_changed.emit()

    def set_inspection_failed(self, message):
        self.summary_label.setText(message)
        self.refresh_btn.setEnabled(True)
        self.select_all_btn.setEnabled(False)
        self.select_none_btn.setEnabled(False)
        self.selection_changed.emit()

    def populate(self, courses, inspection_warning=""):
        self.refresh_btn.setEnabled(True)
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        self._rows.clear()

        incomplete_count = 0
        for course in courses:
            row = self.table.rowCount()
            self.table.insertRow(row)
            completed = is_course_complete(course) is True
            duration_failed = bool(course.get("duration_detail_error"))
            selectable = not completed and not duration_failed
            if not completed:
                incomplete_count += 1

            check_item = QTableWidgetItem()
            flags = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
            if selectable:
                flags |= Qt.ItemFlag.ItemIsUserCheckable
                check_item.setCheckState(Qt.CheckState.Unchecked)
            check_item.setFlags(flags)
            self.table.setItem(row, 0, check_item)

            unit_name = course.get("unit_name", f"单元 {course.get('unit_index', 0) + 1}")
            location = course.get("location", course.get("name", course.get("id", "")))
            unit_item = QTableWidgetItem(unit_name)
            unit_item.setToolTip(unit_name)
            self.table.setItem(row, 1, unit_item)
            course_item = QTableWidgetItem(location)
            course_item.setToolTip(location)
            self.table.setItem(row, 2, course_item)
            status_item = QTableWidgetItem(completion_label(course))
            if completed:
                status_item.setText("已完成")
                status_item.setForeground(QColor("#1b5e20"))
            elif duration_failed:
                status_item.setText("时长获取失败")
                status_item.setForeground(QColor("#b71c1c"))
            else:
                status_item.setText("未完成，待处理")
                status_item.setForeground(QColor("#b43b00"))
            self.table.setItem(row, 3, status_item)

            used_seconds = self._used_seconds(course)
            used_item = QTableWidgetItem(
                format_duration(used_seconds) if used_seconds else "未知"
            )
            self.table.setItem(row, 4, used_item)

            duration, from_platform = self._planned_seconds(course)
            if duration_failed:
                duration = 0
                from_platform = False
            duration_spin = QSpinBox()
            duration_spin.setRange(0 if duration_failed else 1, 86400)
            duration_spin.setValue(duration)
            duration_spin.setSuffix(" 秒")
            duration_spin.setEnabled(selectable)
            if duration_failed:
                duration_spin.setToolTip(
                    "无法从平台获取该课程的真实要求时长，"
                    "请重新检查或查看运行日志"
                )
            elif from_platform:
                duration_spin.setToolTip("根据平台要求时长与已学时长计算出的剩余时长")
            else:
                duration_spin.setToolTip("平台返回的要求时长为 0 秒")
            duration_spin.valueChanged.connect(self._on_duration_changed)
            self.table.setCellWidget(row, 5, duration_spin)

            self._rows[course_key(course)] = {
                "row": row,
                "course": dict(course),
                "completed": completed,
                "duration_failed": duration_failed,
            }
            self._apply_row_style(
                row,
                (
                    "completed"
                    if completed
                    else "error"
                    if duration_failed
                    else "incomplete"
                ),
            )

        self.table.blockSignals(False)
        self._apply_filter()
        warning = f"\n检查提示：{inspection_warning}" if inspection_warning else ""
        self.summary_label.setText(
            f"共检查 {len(courses)} 门课程，未完成 {incomplete_count} 门。"
            f"勾选后点击“开始专项完成”。{warning}"
        )
        self.select_all_btn.setEnabled(incomplete_count > 0)
        self.select_none_btn.setEnabled(incomplete_count > 0)
        self.progress_label.setText("进度：尚未开始")
        self._update_summary()

    def selected_courses(self):
        selected = []
        for entry in self._rows.values():
            row = entry["row"]
            if entry["completed"] or entry["duration_failed"]:
                continue
            check_item = self.table.item(row, 0)
            if check_item.checkState() != Qt.CheckState.Checked:
                continue
            spin = self.table.cellWidget(row, 5)
            course = dict(entry["course"])
            course["duration_seconds"] = spin.value()
            if course["duration_seconds"] <= 0:
                continue
            selected.append(course)
        return selected

    def select_all_incomplete(self):
        self.table.blockSignals(True)
        for entry in self._rows.values():
            if not entry["completed"] and not entry["duration_failed"]:
                self.table.item(entry["row"], 0).setCheckState(Qt.CheckState.Checked)
        self.table.blockSignals(False)
        self._update_summary()

    def select_none(self):
        self.table.blockSignals(True)
        for entry in self._rows.values():
            if not entry["completed"] and not entry["duration_failed"]:
                self.table.item(entry["row"], 0).setCheckState(Qt.CheckState.Unchecked)
        self.table.blockSignals(False)
        self._update_summary()

    def mark_started(self, course):
        entry = self._rows.get(course_key(course))
        if not entry:
            return
        status_item = self.table.item(entry["row"], 3)
        status_item.setText("进行中")
        status_item.setForeground(QColor("#0d47a1"))
        self._apply_row_style(entry["row"], "running")

    def mark_finished(self, result):
        course = result.get("course", {})
        entry = self._rows.get(course_key(course))
        if not entry:
            return
        row = entry["row"]
        status_item = self.table.item(row, 3)
        check_item = self.table.item(row, 0)
        spin = self.table.cellWidget(row, 5)
        if result.get("success"):
            status_item.setText("平台确认完成")
            status_item.setForeground(QColor("#2e7d32"))
            check_item.setCheckState(Qt.CheckState.Unchecked)
            check_item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            spin.setEnabled(False)
            entry["completed"] = True
            self._apply_row_style(row, "completed")
        else:
            status_item.setText("失败，可重试")
            status_item.setForeground(QColor("#b71c1c"))
            check_item.setFlags(
                Qt.ItemFlag.ItemIsEnabled
                | Qt.ItemFlag.ItemIsSelectable
                | Qt.ItemFlag.ItemIsUserCheckable
            )
            spin.setEnabled(True)
            self._apply_row_style(row, "failed")
        self._apply_filter()
        self._update_summary()

    def set_progress(self, completed, total):
        self.progress_label.setText(f"进度：{completed}/{total}（{completed * 100 // max(1, total)}%）")

    def set_running(self, running):
        self._running = running
        self.refresh_btn.setEnabled(not running)
        self.select_all_btn.setEnabled(not running)
        self.select_none_btn.setEnabled(not running)
        self.concurrent_spin.setEnabled(not running)
        self.table.setEnabled(not running)

    def _on_item_changed(self, _item):
        self._update_summary()

    def _on_duration_changed(self, _value):
        self._update_summary()

    def _apply_filter(self, _state=None):
        incomplete_only = self.incomplete_only_checkbox.isChecked()
        for entry in self._rows.values():
            self.table.setRowHidden(
                entry["row"],
                incomplete_only and entry["completed"],
            )
        self._update_summary()

    def _apply_row_style(self, row, state):
        color_map = {
            "incomplete": "#fff7e6",
            "completed": "#e8f5e9",
            "running": "#e3f2fd",
            "failed": "#ffebee",
            "error": "#ffebee",
        }
        background = QColor(color_map.get(state, "#ffffff"))
        for column in range(5):
            item = self.table.item(row, column)
            if item:
                item.setBackground(background)
        spin = self.table.cellWidget(row, 5)
        if spin:
            spin.setStyleSheet(f"background-color: {background.name()};")

    def _update_summary(self):
        total = len(self._rows)
        incomplete = sum(
            1 for entry in self._rows.values() if not entry["completed"]
        )
        completed = total - incomplete
        failed = sum(
            1 for entry in self._rows.values() if entry["duration_failed"]
        )
        selected = self.selected_courses()
        total_seconds = sum(course["duration_seconds"] for course in selected)
        hidden_text = ""
        if self.incomplete_only_checkbox.isChecked() and completed:
            hidden_text = f"，已隐藏已完成 {completed} 门"
        failed_text = f"，时长获取失败 {failed} 门" if failed else ""
        self.summary_label.setText(
            f"共 {total} 门，未完成 {incomplete} 门{failed_text}{hidden_text}，"
            f"已选择 {len(selected)} 门，"
            f"计划完成时长合计 {format_duration(total_seconds)}。"
        )
        self.selection_changed.emit()

    @staticmethod
    def _used_seconds(course):
        try:
            return max(0, int(course.get("used_seconds", 0)))
        except (TypeError, ValueError):
            learned = str(course.get("learntime", ""))
            parts = learned.split(":")
            if len(parts) == 3:
                try:
                    return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
                except ValueError:
                    pass
        return 0

    @staticmethod
    def _planned_seconds(course):
        remaining = course.get("remaining_seconds")
        if remaining is not None:
            try:
                return max(1, int(remaining)), True
            except (TypeError, ValueError):
                pass
        duration, from_platform = extract_course_duration(course, 1)
        if from_platform:
            return duration, True
        return 0, False


class TargetedCompletionWindow(QDialog):
    """Standalone resizable window for targeted course completion."""

    start_requested = pyqtSignal()
    stop_requested = pyqtSignal()

    def __init__(self, parent=None, persist_layout=True):
        super().__init__(parent, Qt.Window)
        self._settings = (
            QSettings("Auto_WeLearn", "TargetedCompletionWindow")
            if persist_layout
            else None
        )
        self._force_close = False
        self.setWindowTitle("专项完成 - 未完成课程")
        self.setWindowFlags(
            Qt.Window
            | Qt.WindowMinMaxButtonsHint
            | Qt.WindowCloseButtonHint
        )
        self.setMinimumSize(820, 540)
        self.resize(1080, 720)

        layout = QVBoxLayout(self)
        self.panel = TargetedCompletionPanel()
        layout.addWidget(self.panel, 1)

        controls = QHBoxLayout()
        self.start_btn = QPushButton("开始专项完成")
        self.start_btn.setEnabled(False)
        self.start_btn.clicked.connect(self.start_requested.emit)
        self.stop_btn = QPushButton("停止")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_requested.emit)
        controls.addWidget(self.start_btn)
        controls.addWidget(self.stop_btn)
        controls.addStretch()
        layout.addLayout(controls)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        if self._settings:
            geometry = self._settings.value("geometry")
            if geometry:
                self.restoreGeometry(geometry)

    def set_loading(self, message):
        self.panel.set_loading(message)
        self.update_start_button(False)

    def set_inspection_failed(self, message):
        self.panel.set_inspection_failed(message)
        self.update_start_button(False)

    def populate(self, courses, inspection_warning=""):
        self.panel.populate(courses, inspection_warning)
        self.update_start_button(bool(self.panel.selected_courses()))

    def update_start_button(self, enabled):
        self.start_btn.setEnabled(bool(enabled))

    def set_running(self, running):
        self.panel.set_running(running)
        self.start_btn.setEnabled(
            not running and bool(self.panel.selected_courses())
        )
        self.stop_btn.setEnabled(running)
        if not running:
            self.progress_bar.setVisible(False)

    def set_progress(self, completed, total):
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, max(1, total))
        self.progress_bar.setValue(completed)
        self.panel.set_progress(completed, total)

    def force_close(self):
        self._force_close = True
        self.close()

    def _save_geometry(self):
        if self._settings:
            self._settings.setValue("geometry", self.saveGeometry())

    def hideEvent(self, event):
        self._save_geometry()
        super().hideEvent(event)

    def closeEvent(self, event):
        self._save_geometry()
        if self._force_close:
            event.accept()
            return
        self.hide()
        event.ignore()
