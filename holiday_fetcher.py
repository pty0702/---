# holiday_fetcher.py
import json
import os
import urllib.request
import ssl
import time
from typing import List, Optional, Dict
from PyQt5.QtWidgets import QMessageBox
from constants import HOLIDAY_CACHE_DIR

class HolidayFetcher:
    def __init__(self, parent=None):
        self.parent = parent
        os.makedirs(HOLIDAY_CACHE_DIR, exist_ok=True)

    def fetch_holidays_for_year(self, year_str: str) -> Optional[List[Dict]]:
        local_file = os.path.join(HOLIDAY_CACHE_DIR, f"{year_str}.json")

        # 尝试本地缓存
        if os.path.exists(local_file):
            try:
                with open(local_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    holidays = [
                        {"date": day["date"], "name": day.get("name", "节假日")}
                        for day in data.get("days", [])
                        if day.get("isOffDay") is True
                    ]
                    return holidays
            except Exception as e:
                print(f"本地缓存 {local_file} 加载失败: {e}")

        # 联网下载
        url = f"https://raw.githubusercontent.com/NateScarlet/holiday-cn/master/{year_str}.json"
        max_retries = 3
        for attempt in range(max_retries):
            try:
                context = ssl._create_unverified_context()
                with urllib.request.urlopen(url, timeout=15, context=context) as response:
                    raw_data = json.load(response)
                    holidays = [
                        {"date": day["date"], "name": day.get("name", "节假日")}
                        for day in raw_data.get("days", [])
                        if day.get("isOffDay") is True
                    ]
                    with open(local_file, 'w', encoding='utf-8') as f:
                        json.dump(raw_data, f, ensure_ascii=False, indent=2)
                    return holidays
            except Exception as e:
                if attempt == max_retries - 1:
                    QMessageBox.critical(
                        self.parent,
                        "网络错误",
                        f"无法获取 {year_str} 年节假日安排。\n"
                        f"请检查网络连接，或稍后再试。\n\n"
                        f"错误详情：{str(e)}"
                    )
                    return None
                time.sleep(2)
        return None