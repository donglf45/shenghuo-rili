# -*- coding: utf-8 -*-
# 把黄历宜忌合并进 calendar.ics（保留原条目，去重后写入）
import datetime, os
from lunar_python import Solar

BASE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(BASE, "calendar.ics")
OUT = os.path.join(BASE, "calendar.ics")
START = datetime.date(2026, 1, 1)
DAYS = 730
TZ = "TZID=Asia/Shanghai"
STAMP = datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")


def fmt(dt):
    return dt.strftime("%Y%m%dT%H%M%S")


def esc(s):
    return (s or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def fold(line):
    b = line.encode("utf-8")
    if len(b) <= 73:
        return line
    out, cur, curlen = [], "", 0
    for ch in line:
        l = len(ch.encode("utf-8")) + (1 if cur else 0)
        if curlen + l > 73:
            out.append(cur)
            cur, curlen = " " + ch, len(ch.encode("utf-8")) + 1
        else:
            cur += ch
            curlen += l
    if cur:
        out.append(cur)
    return "\r\n".join(out)


def vev(uid, d, title, desc):
    nxt = d + datetime.timedelta(days=1)
    L = [
        "BEGIN:VEVENT",
        f"UID:{uid}",
        f"DTSTAMP:{STAMP}",
        f"DTSTART;VALUE=DATE:{d.strftime('%Y%m%d')}",
        f"DTEND;VALUE=DATE:{nxt.strftime('%Y%m%d')}",
        f"SUMMARY:{esc(title)}",
    ]
    if desc:
        L.append(f"DESCRIPTION:{esc(desc)}")
    L.append("TRANSP:TRANSPARENT")
    L.append("END:VEVENT")
    return "\r\n".join(fold(x) for x in L)


def main():
    # 读原有条目（保留到 END:VCALENDAR 之前）
    if os.path.exists(MAIN):
        raw = open(MAIN, "r", encoding="utf-8").read()
    else:
        raw = "BEGIN:VCALENDAR\r\nPRODID:-//shenghuo-rili//CN\r\nVERSION:2.0\r\nEND:VCALENDAR\r\n"
    idx = raw.rfind("END:VCALENDAR")
    head = raw[:idx]
    # 去掉已有的黄历条目（避免重复）
    blocks = head.split("BEGIN:VEVENT")
    keep = [blocks[0]]
    for b in blocks[1:]:
        if "HUANGLI-" not in b:
            keep.append("BEGIN:VEVENT" + b)
    head = "".join(keep)

    parts = [head]
    for i in range(DAYS):
        d = START + datetime.timedelta(days=i)
        lunar = Solar.fromYmd(d.year, d.month, d.day).getLunar()
        yi = lunar.getDayYi() or []
        ji = lunar.getDayJi() or []
        title = f"黄历 农历{lunar.getMonthInChinese()}月{lunar.getDayInChinese()}"
        if yi:
            title += " 宜" + "、".join(yi[:4])
        desc = f"宜：{'、'.join(yi) or '—'}\n忌：{'、'.join(ji) or '—'}"
        desc += f"\n干支年：{lunar.getYearInGanZhiExact()}"
        desc += f"\n干支月：{lunar.getMonthInGanZhiExact()}"
        desc += f"\n干支日：{lunar.getDayInGanZhiExact()}"
        desc += f"\n值神：{lunar.getDayTianShen()}"
        desc += f"\n冲煞：{lunar.getDayChongDesc()}"
        parts.append(vev(f"HUANGLI-{d.isoformat()}@shenghuo-rili", d, title, desc))
    parts.append("END:VCALENDAR\r\n")
    open(OUT, "w", encoding="utf-8").write("\r\n".join(parts))
    n = "\r\n".join(parts).count("BEGIN:VEVENT")
    print(f"[OK] 黄历合并完成，共 {n} 条")


if __name__ == "__main__":
    main()
