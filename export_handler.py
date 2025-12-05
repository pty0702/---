# export_handler.py
from PyQt5.QtWidgets import QMessageBox
from PyQt5.QtCore import QDate, Qt
from holiday_fetcher import HolidayFetcher


class ExportHandler:
    def __init__(self, note_manager, parent=None):
        self.note_manager = note_manager
        self.parent = parent
        self.holiday_fetcher = HolidayFetcher(parent)
        self._holiday_cache = {}

    def export_summary(self, start_date: QDate, end_date: QDate, today: QDate):
        try:
            if end_date > today:
                QMessageBox.warning(self.parent, "日期无效", "不能导出未来的日期！\n结束日期已自动调整为今天。")
                end_date = QDate(today)

            if start_date > end_date:
                QMessageBox.warning(self.parent, "无效日期", "开始日期不能晚于结束日期！")
                return

            years_needed = {str(y) for y in range(start_date.year(), end_date.year() + 1)}
            for year in years_needed:
                if year not in self._holiday_cache:
                    holidays = self.holiday_fetcher.fetch_holidays_for_year(year)
                    if holidays is None:
                        QMessageBox.critical(self.parent, "错误", f"无法获取 {year} 年节假日数据。")
                        return
                    self._holiday_cache[year] = holidays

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

            vacation_dates = []
            overtime_dates = []
            working_days_count = 0
            current_date = QDate(start_date)

            while current_date <= end_date:
                date_str = current_date.toString("yyyy-MM-dd")
                is_vacation = False
                is_overtime = False

                if date_str in self.note_manager.notes:
                    note_info = self.note_manager.notes[date_str]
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

            result_lines = [
                f"日期范围: {start_date.toString('yyyy年MM月dd日')} 至 {end_date.toString('yyyy年MM月dd日')}",
                "=" * 40
            ]

            if overtime_dates:
                result_lines.extend([
                    f"\n【加班详情】:",
                    f"  总计加班: {len(overtime_dates)} 天",
                    "  加班日期:"
                ])
                result_lines.extend([f"    - {d}" for d in overtime_dates])
            else:
                result_lines.append(f"\n【加班详情】: 此期间无加班记录。")

            if vacation_dates:
                result_lines.extend([
                    f"\n【休假详情】:",
                    f"  总计休假: {len(vacation_dates)} 天",
                    "  休假日期:"
                ])
                result_lines.extend([f"    - {d}" for d in vacation_dates])
            else:
                result_lines.append(f"\n【休假详情】: 此期间无休假记录。")

            if holiday_display_list:
                result_lines.append(f"\n【涉及的法定节假日】:")
                for date_str, name in holiday_display_list:
                    status = "休假"
                    note = ""
                    if date_str in self.note_manager.notes:
                        color = self.note_manager.notes[date_str].get("color")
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

            msg_box = QMessageBox(self.parent)
            msg_box.setWindowTitle("导出摘要")
            msg_box.setText("\n".join(result_lines))
            msg_box.setTextInteractionFlags(Qt.TextSelectableByMouse)
            msg_box.exec_()

        except Exception as e:
            QMessageBox.critical(self.parent, "内部错误", f"生成摘要失败：{str(e)}")
            raise