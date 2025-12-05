# ui_main_window.py
import sys
import os
from PyQt5.QtWidgets import (
    QDialog, QFormLayout, QDateEdit, QDialogButtonBox, QVBoxLayout,QMainWindow, QTableWidgetItem,QInputDialog
)
from PyQt5.QtCore import QDate, Qt
from PyQt5 import uic
# 改为绝对导入（去掉点）
from note_manager import NoteManager
from export_handler import ExportHandler
from time_display import TimeDisplay
from constants import NOTES_FILE
from weather_app import WeatherWorker
class MyApp(QMainWindow):
    def __init__(self):
        super().__init__()
        # Load UI
        uic.loadUi(r'D:\Qt\5.12.0\mingw73_64\bin\newpro.ui', self)

        # Initialize components
        self.note_manager = NoteManager(calendar_widget=self.calendarWidget)
        self.export_handler = ExportHandler(self.note_manager, parent=self)
        self.time_display = TimeDisplay(self.textEdit, parent=self)
        self.pushButton.clicked.connect(self.time_display.start_realtime)

        # Menu actions
        if hasattr(self, 'export_this_month'):
            self.export_this_month.triggered.connect(self.export_this_month_handler)
        if hasattr(self, 'export_last_month'):
            self.export_last_month.triggered.connect(self.export_last_month_handler)
        if hasattr(self, 'export_custom_range'):
            self.export_custom_range.triggered.connect(self.export_custom_range_handler)

        # Calendar setup
        if hasattr(self, 'calendarWidget'):
            self.calendarWidget.activated.connect(self.on_calendar_clicked)
            self.calendarWidget.setContextMenuPolicy(Qt.CustomContextMenu)
            self.calendarWidget.customContextMenuRequested.connect(self.show_context_menu)

        self.note_manager.apply_saved_colors()

        # 初始化下拉框
        self.comboBox.addItems(["北京", "涿州", "高碑店"])
        self.comboBox.currentTextChanged.connect(self.on_city_changed)

        self.comboBox.setCurrentText("涿州")

    def on_city_changed(self, city_name):
        """城市切换时触发"""
        # 启动天气线程
        self.worker = WeatherWorker(city_name)
        self.worker.weather_ready.connect(self.update_weather_table)
        self.worker.error_occurred.connect(self.on_weather_error)
        self.worker.start()

    def update_weather_table(self, forecasts):
        """更新 weatherTable 表格"""
        table = self.weatherTable
        table.setRowCount(len(forecasts))
        table.setColumnCount(5)
        table.setHorizontalHeaderLabels(["日期", "天气", "最高/最低 (°C)", "日出", "日落"])

        for row, f in enumerate(forecasts):
            table.setItem(row, 0, QTableWidgetItem(f["date"]))
            table.setItem(row, 1, QTableWidgetItem(f["weather"]))
            temp_text = f"{f['temp_max']}° / {f['temp_min']}°"
            table.setItem(row, 2, QTableWidgetItem(temp_text))
            table.setItem(row, 3, QTableWidgetItem(f["sunrise"]))
            table.setItem(row, 4, QTableWidgetItem(f["sunset"]))

        table.resizeColumnsToContents()

    def on_weather_error(self, msg):
        """处理天气加载错误"""
        print(msg)  # 可替换为 QMessageBox 弹窗
        self.weatherTable.setRowCount(0)

    def _get_date_range_from_dialog(self):
        """从 date_range_dialog.ui 加载对话框，获取用户选择的日期范围"""
        try:
            dialog = QDialog(self)
            uic.loadUi(r'D:\Qt\5.12.0\mingw73_64\bin\date_range_dialog.ui', dialog)
        except Exception as e:
            QMessageBox.critical(self, "UI 加载失败", f"无法加载 date_range_dialog.ui:\n{str(e)}")
            return None, None

        start_edit = dialog.dateEditStart
        end_edit = dialog.dateEditEnd

        today = QDate.currentDate()
        start_edit.setDate(QDate(today.year(), today.month(), 1))
        end_edit.setDate(today)
        start_edit.setMaximumDate(today)
        end_edit.setMaximumDate(today)
        start_edit.setCalendarPopup(True)
        end_edit.setCalendarPopup(True)

        if dialog.exec_() == QDialog.Accepted:
            start = start_edit.date()
            end = end_edit.date()
            if start > end:
                QMessageBox.warning(self, "日期错误", "开始日期不能晚于结束日期！")
                return self._get_date_range_from_dialog()
            return start, end
        else:
            return None, None

    def on_calendar_clicked(self, date: QDate):
        date_str = date.toString("yyyy-MM-dd")
        old_note = self.note_manager.get_note_for_date(date_str)
        note, ok = QInputDialog.getMultiLineText(
            self,
            "记录笔记",
            f"日期：{date.toString('yyyy年MM月dd日')}\n请输入笔记：",
            old_note
        )
        if ok:
            self.note_manager.set_note_for_date(date_str, note)
            QMessageBox.information(self, "成功", "笔记已保存！")

    def show_context_menu(self, pos):
        if not hasattr(self, 'calendarWidget'):
            return
        date = self.calendarWidget.selectedDate()
        menu = QMenu(self)
        action_pink = QAction("标记为休假（粉色）", self)
        action_green = QAction("标记为加班（绿色）", self)
        action_clear = QAction("清除标记", self)

        action_pink.triggered.connect(lambda: self.note_manager.set_color_for_date(date.toString("yyyy-MM-dd"), "pink"))
        action_green.triggered.connect(lambda: self.note_manager.set_color_for_date(date.toString("yyyy-MM-dd"), "green"))
        action_clear.triggered.connect(lambda: self.note_manager.set_color_for_date(date.toString("yyyy-MM-dd"), None))

        menu.addAction(action_pink)
        menu.addAction(action_green)
        menu.addAction(action_clear)
        menu.exec_(self.calendarWidget.mapToGlobal(pos))

    def export_this_month_handler(self):
        today = QDate.currentDate()
        start_date = QDate(today.year(), today.month(), 1)
        end_date = today
        # ✅ 不再设置 dateEdit / dateEdit_2
        self.export_handler.export_summary(start_date, end_date, today)

    def export_last_month_handler(self):
        today = QDate.currentDate()
        last_month = today.addMonths(-1)
        start_date = QDate(last_month.year(), last_month.month(), 1)
        end_date = start_date.addMonths(1).addDays(-1)
        # ✅ 不再设置 dateEdit / dateEdit_2
        self.export_handler.export_summary(start_date, end_date, today)

    def export_custom_range_handler(self):
        start_date, end_date = self._get_date_range_from_dialog()
        if start_date is None or end_date is None:
            return
        today = QDate.currentDate()
        self.export_handler.export_summary(start_date, end_date, today)