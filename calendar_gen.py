# -*- coding: utf-8 -*-
"""生活日历生成器：读取节假日源，生成 my_calendar.ics"""
import json, os
from datetime import datetime, timedelta

try:
    from holiday_source import get_holidays
except Exception:
    get_holidays = None

BASE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(BASE, "holiday_cache.json")
OUT = os.path.join(BASE, "my_calendar.ics")

def build_events(year):
    events = []
    if get_holidays:
        for item in get_holidays(year):
            events.append(item)
    return events

def write_ics(events):
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//LifeCalendar//CN", "CALSCALE:GREGORIAN"]
    for e in events:
        lines += ["BEGIN:VEVENT",
                 f"UID:{e.get('uid','evt')}@lifecalendar",
                 f"DTSTART;VALUE=DATE:{e['date'].replace('-','')}",
                 f"DTEND;VALUE=DATE:{(datetime.strptime(e['date'],'%Y-%m-%d')+timedelta(days=1)).strftime('%Y%m%d')}",
                 f"SUMMARY:{e.get('name','')}",
                 "END:VEVENT"]
    lines.append("END:VCALENDAR")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\r\n".join(lines))

if __name__ == "__main__":
    y = datetime.now().year
    ev = build_events(y)
    if ev:
        write_ics(ev)
        with open(CACHE, "w", encoding="utf-8") as f:
            json.dump({"year": y, "events": ev}, f, ensure_ascii=False)
    print("events:", len(ev))
