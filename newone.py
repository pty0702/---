import sys
import json
import os,time
import urllib.request
import ssl
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QInputDialog, QMessageBox, QMenu, QAction
)
from typing import Optional
from PyQt5.QtGui import QTextCharFormat, QColor
from PyQt5.QtCore import QTimer, QTime, QDate, Qt
from PyQt5 import uic

# 笔记保存文件
NOTES_FILE = "diary_notes.json"


class MyApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.today = QDate.currentDate()  # ✅ 程序启动时的“今天”

        # 🔧 修复：使用 self.today，而不是未定义的 today
        start_date = QDate(self.today.year(), self.today.month(), 1)
        end_date = self.today

        self._holiday_cache = {}  # 节假日缓存

        # 加载 UI
        uic.loadUi(r'D:\Qt\5.12.0\mingw73_64\bin\newpro.ui', self)

        # 初始化组件
        self.timer = QTimer(self)
        self.pushButton.clicked.connect(self.start_realtime)
        self.timer.timeout.connect(self.uptime)

        # 导出菜单连接
        if hasattr(self, 'export_this_month'):
            self.export_this_month.triggered.connect(self.export_this_month_handler)
        if hasattr(self, 'export_last_month'):
            self.export_last_month.triggered.connect(self.export_last_month_handler)
        if hasattr(self, 'export_custom_range'):
            self.export_custom_range.triggered.connect(self.export_custom_range_handler)

        # 日历初始化
        self.current_selected_date = None
        if hasattr(self, 'calendarWidget'):
            self.calendarWidget.activated.connect(self.on_calendar_clicked)
            self.calendarWidget.setContextMenuPolicy(Qt.CustomContextMenu)
            self.calendarWidget.customContextMenuRequested.connect(self.show_context_menu)
            self.dateEdit.setDate(start_date)
            self.dateEdit_2.setDate(end_date)
            self.current_selected_date = self.calendarWidget.selectedDate()

        # 加载笔记（只加载一次！）
        self.notes = self.load_notes()
        self.apply_saved_colors()

        # 设置 dateEdit 格式
        if hasattr(self, 'dateEdit'):
            self.dateEdit.setDisplayFormat("yyyy-MM-dd")
            self.dateEdit.setCalendarPopup(True)
        if hasattr(self, 'dateEdit_2'):
            self.dateEdit_2.setDisplayFormat("yyyy-MM-dd")
            self.dateEdit_2.setCalendarPopup(True)

    # ==================== 日历交互 ====================
    def on_calendar_clicked(self, date: QDate):
        """点击日历某一天时触发"""
        date_str = date.toString("yyyy-MM-dd")

        # 兼容新旧格式
        old_note = ""
        if date_str in self.notes:
            entry = self.notes[date_str]
            if isinstance(entry, dict):
                old_note = entry.get("text", "")
            else:  # 旧格式：纯字符串
                old_note = str(entry)
                self.notes[date_str] = {"text": old_note, "color": None}
                self.save_notes()

        note, ok = QInputDialog.getMultiLineText(
            self,
            "记录笔记",
            f"日期：{date.toString('yyyy年MM月dd日')}\n请输入笔记：",
            old_note
        )

        if ok:
            current_color = self.notes.get(date_str, {}).get("color") if date_str in self.notes else None
            self.notes[date_str] = {"text": note, "color": current_color}
            self.save_notes()
            QMessageBox.information(self, "成功", "笔记已保存！")

    def show_context_menu(self, pos):
        if not hasattr(self, 'calendarWidget'):
            return
        date = self.calendarWidget.selectedDate()
        menu = QMenu(self)

        action_pink = QAction("标记为休假（粉色）", self)
        action_green = QAction("标记为加班（绿色）", self)
        action_clear = QAction("清除标记", self)

        action_pink.triggered.connect(lambda: self.set_date_color(date, "pink"))
        action_green.triggered.connect(lambda: self.set_date_color(date, "green"))
        action_clear.triggered.connect(lambda: self.set_date_color(date, None))

        menu.addAction(action_pink)
        menu.addAction(action_green)
        menu.addAction(action_clear)
        menu.exec_(self.calendarWidget.mapToGlobal(pos))

    def set_date_color(self, qdate: QDate, color_name: Optional[str]):
        date_str = qdate.toString("yyyy-MM-dd")
        if date_str not in self.notes:
            self.notes[date_str] = {"text": "", "color": None}
        self.notes[date_str]["color"] = color_name
        self.save_notes()
        self.apply_color_to_date(qdate, color_name)

    def apply_color_to_date(self, qdate: QDate, color_name: Optional[str]):
        fmt = QTextCharFormat()
        if color_name:
            fmt.setBackground(QColor(color_name))
        else:
            fmt.setBackground(Qt.transparent)
        if hasattr(self, 'calendarWidget'):
            self.calendarWidget.setDateTextFormat(qdate, fmt)

    def apply_saved_colors(self):
        for date_str, info in self.notes.items():
            if isinstance(info, dict):
                color = info.get("color")
                if color:
                    qdate = QDate.fromString(date_str, "yyyy-MM-dd")
                    self.apply_color_to_date(qdate, color)

    # ==================== 笔记持久化 ====================
    def load_notes(self):
        if os.path.exists(NOTES_FILE):
            try:
                with open(NOTES_FILE, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # 自动升级旧格式
                    for key, value in data.items():
                        if isinstance(value, str):
                            data[key] = {"text": value, "color": None}
                    return data
            except Exception:
                pass
        return {}

    def save_notes(self):
        try:
            with open(NOTES_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.notes, f, ensure_ascii=False, indent=2)
        except Exception as e:
            QMessageBox.warning(self, "保存失败", f"笔记保存失败：{str(e)}")

    # ==================== 时间显示 ====================
    def uptime(self):
        current_time_real = QTime.currentTime()
        current_time = current_time_real.toString("hh:mm:ss")
        work_begin_time = QTime(8, 30)
        work_time_seconds = work_begin_time.secsTo(current_time_real)
        work_time_hour = round(work_time_seconds / 3600, 2)
        if hasattr(self, 'textEdit'):
            self.textEdit.setPlainText(f"当前时间：{current_time}\n我工作了{work_time_hour}小时了")

    def start_realtime(self):
        self.timer.start(1000)
        self.uptime()

    # ==================== 导出功能 ====================
    def export_this_month_handler(self):
        today = QDate.currentDate()
        start_date = QDate(today.year(), today.month(), 1)
        end_date = today
        self.dateEdit.setDate(start_date)
        self.dateEdit_2.setDate(end_date)
        self.export_summary()

    def export_last_month_handler(self):
        today = QDate.currentDate()
        last_month = today.addMonths(-1)
        start_date = QDate(last_month.year(), last_month.month(), 1)
        end_date = start_date.addMonths(1).addDays(-1)
        self.dateEdit.setDate(start_date)
        self.dateEdit_2.setDate(end_date)
        self.export_summary()

    def export_custom_range_handler(self):
        self.export_summary()

    def export_summary(self):
        """导出指定日期范围内的摘要信息（含自动联网获取节假日）"""
        if not (hasattr(self, 'dateEdit') and hasattr(self, 'dateEdit_2')):
            QMessageBox.warning(self, "错误", "缺少日期选择控件 (dateEdit 或 dateEdit_2)")
            return

        start_date = self.dateEdit.date()
        end_date = self.dateEdit_2.date()
        today = QDate.currentDate()  # 动态获取真实今天

        if end_date > today:
            QMessageBox.warning(self, "日期无效", "不能导出未来的日期！\n结束日期已自动调整为今天。")
            end_date = today
            self.dateEdit_2.setDate(today)

        if start_date > end_date:
            QMessageBox.warning(self, "无效日期", "开始日期不能晚于结束日期！")
            return

        # 获取所需年份
        years_needed = {str(y) for y in range(start_date.year(), end_date.year() + 1)}

        # 加载节假日
        for year in years_needed:
            if year not in self._holiday_cache:
                holidays = self._fetch_holidays_for_year(year)
                if holidays is None:
                    return
                self._holiday_cache[year] = holidays

        # 构建节假日表
        holiday_lookup = {}
        holiday_display_list = []
        for year in years_needed:
            for item in self._holiday_cache[year]:
                date_str = item["date"]
                qdate = QDate.fromString(date_str, "yyyy-MM-dd")
                if start_date <= qdate <= end_date:
                    holiday_lookup[date_str] = item["name"]
                    holiday_display_list.append((date_str, item["name"]))
        holiday_display_list.sort()

        # 遍历统计
        vacation_dates = []
        overtime_dates = []
        working_days_count = 0
        current_date = QDate(start_date)

        while current_date <= end_date:
            date_str = current_date.toString("yyyy-MM-dd")
            is_vacation = False
            is_overtime = False

            if date_str in self.notes:
                note_info = self.notes[date_str]
                if isinstance(note_info, dict):
                    color = note_info.get("color")
                    if color == "pink":
                        is_vacation = True
                    elif color == "green":
                        is_overtime = True

            if not is_overtime and date_str in holiday_lookup:
                is_vacation = True

            day_of_week = current_date.dayOfWeek()

            if is_vacation:
                vacation_dates.append(current_date.toString("yyyy年MM月dd日"))
            if is_overtime:
                overtime_dates.append(current_date.toString("yyyy年MM月dd日"))

            if (1 <= day_of_week <= 5) and not is_vacation:
                working_days_count += 1

            current_date = current_date.addDays(1)

        # 生成报告
        result_lines = [
            f"日期范围: {start_date.toString('yyyy年MM月dd日')} 至 {end_date.toString('yyyy年MM月dd日')}",
            "=" * 40
        ]

        # 加班
        if overtime_dates:
            result_lines.extend([
                f"\n【加班详情】:",
                f"  总计加班: {len(overtime_dates)} 天",
                "  加班日期:"
            ])
            result_lines.extend([f"    - {d}" for d in overtime_dates])
        else:
            result_lines.append(f"\n【加班详情】: 此期间无加班记录。")

        # 休假
        if vacation_dates:
            result_lines.extend([
                f"\n【休假详情】:",
                f"  总计休假: {len(vacation_dates)} 天",
                "  休假日期:"
            ])
            result_lines.extend([f"    - {d}" for d in vacation_dates])
        else:
            result_lines.append(f"\n【休假详情】: 此期间无休假记录。")

        # 节假日明细
        if holiday_display_list:
            result_lines.append(f"\n【涉及的法定节假日】:")
            for date_str, name in holiday_display_list:
                status = "休假"
                note = ""
                if date_str in self.notes:
                    color = self.notes[date_str].get("color")
                    if color == "green":
                        status = "💼 加班"
                        note = "（用户标记为加班）"
                    elif color == "pink":
                        note = "（用户手动标记）"
                result_lines.append(f"  • {date_str}（{name}） → {status}{note}")

        result_lines.extend([
            f"\n【工作日统计】:",
            f"  实际工作天数 (工作日且非休假): {working_days_count} 天"
        ])

        # 显示
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("导出摘要")
        msg_box.setText("\n".join(result_lines))
        msg_box.setTextInteractionFlags(Qt.TextSelectableByMouse)
        msg_box.exec_()





    def _fetch_holidays_for_year(self, year_str: str):
        """
        获取指定年份的节假日数据（优先从本地缓存读取，否则联网下载并保存）
        成功：返回 [{"date": "2025-10-01", "name": "国庆节"}, ...]
        失败：弹窗报错，返回 None
        """
        # 定义本地缓存目录和文件路径
        cache_dir = "holidays"
        os.makedirs(cache_dir, exist_ok=True)  # 自动创建目录
        local_file = os.path.join(cache_dir, f"{year_str}.json")

        # ✅ 1. 先尝试从本地缓存加载
        if os.path.exists(local_file):
            try:
                with open(local_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # 提取放假日期
                    holidays = [
                        {"date": day["date"], "name": day.get("name", "节假日")}
                        for day in data.get("days", [])
                        if day.get("isOffDay") is True
                    ]
                    return holidays
            except Exception as e:
                print(f"本地缓存 {local_file} 加载失败: {e}")
                # 如果本地损坏，继续尝试联网

        # ✅ 2. 本地没有或加载失败 → 联网下载（使用 Gitee 镜像更稳定）
        url = f"https://raw.githubusercontent.com/NateScarlet/holiday-cn/master/{year_str}.json"
        max_retries = 3
        for attempt in range(max_retries):
            try:
                context = ssl._create_unverified_context()
                with urllib.request.urlopen(url, timeout=15, context=context) as response:
                    raw_data = json.load(response)

                    # 提取节假日
                    holidays = [
                        {"date": day["date"], "name": day.get("name", "节假日")}
                        for day in raw_data.get("days", [])
                        if day.get("isOffDay") is True
                    ]

                    # ✅ 3. 保存到本地缓存（便于下次直接使用）
                    with open(local_file, 'w', encoding='utf-8') as f:
                        json.dump(raw_data, f, ensure_ascii=False, indent=2)

                    return holidays

            except Exception as e:
                if attempt == max_retries - 1:
                    QMessageBox.critical(
                        self,
                        "网络错误",
                        f"无法获取 {year_str} 年节假日安排。\n"
                        f"请检查网络连接，或稍后再试。\n\n"
                        f"错误详情：{str(e)}"
                    )
                    return None
                time.sleep(2)  # 重试前等待

        return None
if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MyApp()
    window.show()
    sys.exit(app.exec_())