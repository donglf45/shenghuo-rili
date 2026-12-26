# -*- coding: utf-8 -*-
"""生活日历生成器：读取节假日源，生成 calendar.ics（同时保留 my_calendar.ics 兼容）"""
import json, os
from datetime import datetime, timedelta

try:
    from holiday_source import get_holidays
except Exception:
    get_holidays = None

BASE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(BASE, "holiday_cache.json")
OUT = os.path.join(BASE, "calendar.ics")
OUT_ALT = os.path.join(BASE, "my_calendar.ics")


def build_events(year):
    events = []
    if get_holidays:
        for item in get_holidays(year):
            events.append(item)
    return events


def write_ics(events):
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//LifeCalendar//CN", "CALSCALE:GREGORIAN"]
    for e in events:
        d = e["date"]
        lines += ["BEGIN:VEVENT",
                  f"UID:{e.get('uid', d)}@lifecalendar",
                  f"DTSTART;VALUE=DATE:{d.replace('-', '')}",
                  f"DTEND;VALUE=DATE:{(datetime.strptime(d, '%Y-%m-%d') + timedelta(days=1)).strftime('%Y%m%d')}",
                  f"SUMMARY:{e.get('name', '')}",
                  "END:VEVENT"]
    lines.append("END:VCALENDAR")
    text = "\r\n".join(lines)
    for path in (OUT, OUT_ALT):
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)


if __name__ == "__main__":
    y = datetime.now().year
    ev = build_events(y)
    if ev:
        write_ics(ev)
        with open(CACHE, "w", encoding="utf-8") as f:
            json.dump({"year": y, "events": ev}, f, ensure_ascii=False)
    else:
        # 兜底：写一个只有新年当天事件的有效日历，保证后续步骤不炸
        write_ics([{"date": f"{y}-01-01", "name": "元旦（占位，节假日源未取到）", "uid": f"placeholder-{y}"}])
        print("警告：未取到节假日数据，已写入占位事件")
    print("events:", len(ev))
