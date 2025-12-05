# note_manager.py
import json
import os
from PyQt5.QtGui import QTextCharFormat, QColor
from PyQt5.QtCore import QDate, Qt
from typing import Optional, Dict, Any
from constants import NOTES_FILE

class NoteManager:
    def __init__(self, calendar_widget=None):
        self.calendar_widget = calendar_widget
        self.notes: Dict[str, Dict[str, Any]] = self.load_notes()

    def load_notes(self) -> Dict[str, Dict[str, Any]]:
        if os.path.exists(NOTES_FILE):
            try:
                with open(NOTES_FILE, 'r', encoding='utf-8') as f:
                    data = json.load(f)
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
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.warning(None, "保存失败", f"笔记保存失败：{str(e)}")

    def apply_saved_colors(self):
        if not self.calendar_widget:
            return
        for date_str, info in self.notes.items():
            if isinstance(info, dict):
                color = info.get("color")
                if color:
                    qdate = QDate.fromString(date_str, "yyyy-MM-dd")
                    self.apply_color_to_date(qdate, color)

    def apply_color_to_date(self, qdate: QDate, color_name: Optional[str]):
        fmt = QTextCharFormat()
        if color_name:
            fmt.setBackground(QColor(color_name))
        else:
            fmt.setBackground(Qt.transparent)
        if self.calendar_widget:
            self.calendar_widget.setDateTextFormat(qdate, fmt)

    def get_note_for_date(self, date_str: str) -> str:
        entry = self.notes.get(date_str, {})
        if isinstance(entry, dict):
            return entry.get("text", "")
        return ""

    def set_note_for_date(self, date_str: str, text: str, color: Optional[str] = None):
        current_color = self.notes.get(date_str, {}).get("color") if color is None else color
        self.notes[date_str] = {"text": text, "color": current_color}
        self.save_notes()

    def set_color_for_date(self, date_str: str, color: Optional[str]):
        if date_str not in self.notes:
            self.notes[date_str] = {"text": "", "color": color}
        else:
            self.notes[date_str]["color"] = color
        self.save_notes()
        if self.calendar_widget:
            qdate = QDate.fromString(date_str, "yyyy-MM-dd")
            self.apply_color_to_date(qdate, color)