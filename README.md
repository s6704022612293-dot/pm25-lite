# PM2.5 Data Pipeline

`Open-Meteo API → Python (ETL) → SQLite → SQL → REPORT.md` รันอัตโนมัติทุกวันด้วย GitHub Actions

**[ดูรายงานล่าสุด](REPORT.md)**

## วิธีรัน
    python pipeline.py
    python -m unittest

## จุดเด่น
- ใช้เฉพาะ standard library ของ Python
- รันซ้ำแล้วข้อมูลไม่ซ้ำ (upsert)
- retry เมื่อเรียก API ไม่สำเร็จ, คัดค่าติดลบ, มี unit test
