# weather_app.py
import requests
from datetime import datetime
from PyQt5.QtCore import QThread, pyqtSignal

# 天气代码映射
WEATHER_CODES = {
    0: "晴", 1: "多云", 2: "局部多云", 3: "阴",
    45: "雾", 48: "霜雾",
    51: "小毛毛雨", 53: "中毛毛雨", 55: "大毛毛雨",
    61: "小雨", 63: "中雨", 65: "大雨",
    71: "小雪", 73: "中雪", 75: "大雪",
    95: "雷阵雨"
}

# 城市坐标（北京、涿州、高碑店）
CITY_COORDS = {
    "北京": (39.9042, 116.4074),
    "涿州": (39.4864, 115.9784),
    "高碑店": (39.3252, 115.8555)
}


class WeatherWorker(QThread):
    """后台线程：获取指定城市的天气"""
    weather_ready = pyqtSignal(list)   # 成功时发射数据
    error_occurred = pyqtSignal(str)   # 失败时发射错误信息

    def __init__(self, city_name):
        super().__init__()
        self.city_name = city_name

    def run(self):
        if self.city_name not in CITY_COORDS:
            self.error_occurred.emit(f"未知城市: {self.city_name}")
            return

        lat, lon = CITY_COORDS[self.city_name]
        try:
            url = "https://api.open-meteo.com/v1/forecast"
            params = {
                "latitude": lat,
                "longitude": lon,
                "daily": "weathercode,temperature_2m_max,temperature_2m_min,sunrise,sunset",
                "timezone": "Asia/Shanghai",
                "forecast_days": 4
            }
            resp = requests.get(url, params=params, timeout=10)
            data = resp.json()
            daily = data["daily"]
            forecasts = []
            for i in range(4):
                dt = datetime.fromisoformat(daily["time"][i])
                label = "今天" if i == 0 else dt.strftime("%m-%d")
                wc = daily["weathercode"][i]
                weather = WEATHER_CODES.get(wc, "未知")
                tmax = round(daily["temperature_2m_max"][i])
                tmin = round(daily["temperature_2m_min"][i])
                sunrise = daily["sunrise"][i].split("T")[1][:5]
                sunset = daily["sunset"][i].split("T")[1][:5]
                forecasts.append({
                    "date": label,
                    "weather": weather,
                    "temp_max": tmax,
                    "temp_min": tmin,
                    "sunrise": sunrise,
                    "sunset": sunset
                })
            self.weather_ready.emit(forecasts)
        except Exception as e:
            self.error_occurred.emit(f"网络错误: {str(e)}")