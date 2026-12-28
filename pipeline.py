"""ETL: Open-Meteo -> SQLite -> REPORT.md (ใช้เฉพาะ standard library)"""
import json
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from urllib.request import urlopen

CITIES = {
    "Bangkok": (13.75, 100.50),
    "Chiang Mai": (18.79, 98.98),
    "Khon Kaen": (16.44, 102.83),
    "Chon Buri": (13.36, 100.98),
    "Hat Yai": (7.01, 100.47),
}
AIR = "https://air-quality-api.open-meteo.com/v1/air-quality"
WEATHER = "https://api.open-meteo.com/v1/forecast"


def fetch(url, lat, lon, fields, retries=3):
    query = urlencode({"latitude": lat, "longitude": lon, "hourly": fields,
                       "past_days": 7, "forecast_days": 1, "timezone": "Asia/Bangkok"})
    for attempt in range(1, retries + 1):
        try:
            with urlopen(f"{url}?{query}", timeout=30) as response:
                return json.load(response)["hourly"]
        except OSError:
            if attempt == retries:
                raise
            time.sleep(2 ** attempt)


def clean(value):
    """ค่าติดลบถือว่าผิด ให้เป็นค่าว่าง"""
    return None if value is None or value < 0 else value


def transform(city, air, weather, now):
    rain = dict(zip(weather["time"], weather["precipitation"]))
    return [(city, t, clean(pm), clean(rain.get(t)))
            for t, pm in zip(air["time"], air["pm2_5"])
            if t <= now]  # ตัดค่าพยากรณ์ในอนาคต


def load(db, rows):
    db.execute("""CREATE TABLE IF NOT EXISTS hourly (
        city TEXT, time TEXT, pm2_5 REAL, rain REAL, PRIMARY KEY (city, time))""")
    db.executemany("""INSERT INTO hourly VALUES (?, ?, ?, ?)
        ON CONFLICT (city, time) DO UPDATE SET pm2_5 = excluded.pm2_5, rain = excluded.rain""", rows)
    db.commit()


def report(db):
    lines = ["# รายงาน PM2.5 รายวัน", "",
             "ข้อมูลจาก Open-Meteo (ค่าจากแบบจำลอง ไม่ใช่สถานีตรวจวัด) | วันล่าสุดอาจยังไม่ครบ 24 ชั่วโมง", "",
             "| วันที่ | เมือง | PM2.5 เฉลี่ย (µg/m³) | ฝน (mm) | ชั่วโมงที่มีข้อมูล | กราฟ |",
             "|---|---|---|---|---|---|"]
    query = """SELECT substr(time, 1, 10) AS day, city, AVG(pm2_5), SUM(rain), COUNT(pm2_5)
               FROM hourly GROUP BY day, city HAVING COUNT(pm2_5) > 0
               ORDER BY day DESC, AVG(pm2_5) DESC LIMIT 35"""
    for day, city, pm, rain, hours in db.execute(query):
        rain_text = "-" if rain is None else f"{rain:.1f}"
        bar = "█" * min(round(pm / 5), 30)
        lines.append(f"| {day} | {city} | {pm:.1f} | {rain_text} | {hours} | {bar} |")
    return "\n".join(lines) + "\n"


def main():
    now = datetime.now(timezone(timedelta(hours=7))).strftime("%Y-%m-%dT%H:%M")
    db = sqlite3.connect("air.db")
    for city, (lat, lon) in CITIES.items():
        air = fetch(AIR, lat, lon, "pm2_5")
        weather = fetch(WEATHER, lat, lon, "precipitation")
        rows = transform(city, air, weather, now)
        load(db, rows)
        print(f"{city}: {len(rows)} rows")
    with open("REPORT.md", "w", encoding="utf-8") as f:
        f.write(report(db))
    db.close()
    print("สร้าง REPORT.md แล้ว")


if __name__ == "__main__":
    main()
