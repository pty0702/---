# time_display.py
from PyQt5.QtCore import QTimer, QTime
from PyQt5.QtWidgets import QTextEdit

class TimeDisplay:
    def __init__(self, text_edit: QTextEdit, parent=None):
        self.text_edit = text_edit
        self.timer = QTimer(parent)
        self.timer.timeout.connect(self.update_time)

    def start_realtime(self):
        self.timer.start(1000)
        self.update_time()

    def update_time(self):
        current_time_real = QTime.currentTime()
        current_time = current_time_real.toString("hh:mm:ss")
        work_begin_time = QTime(8, 30)
        work_time_seconds = work_begin_time.secsTo(current_time_real)
        work_time_hour = round(work_time_seconds / 3600, 2)
        self.text_edit.setPlainText(f"当前时间：{current_time}\n我工作了{work_time_hour}小时了")