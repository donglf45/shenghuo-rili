# -*- coding: utf-8 -*-
"""
生活日历 全功能生成脚本
产出：
  calendar.ics   = 法定节假日（含调休上班） + 二十四节气 + 农历每日
  weather.ics    = 未来 7 天天气预报（可选，Open-Meteo，无需 key）
数据源（均走 jsDelivr CDN，GitHub Actions 内可达）：
  https://cdn.jsdelivr.net/gh/NateScarlet/holiday-cn@master/{year}.json
  https://cdn.jsdelivr.net/gh/YangH9/ChinaCalendar@master/cal_lunar.ics
  https://cdn.jsdelivr.net/gh/YangH9/ChinaCalendar@master/cal_solarTerm.ics
"""
import json
import os
import re
import ssl
import urllib.request
from datetime import datetime, timedelta, timezone

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
YEARS = [2026, 2027]
CITY, LAT, LON = "绵阳", 31.4643, 104.7344

UA = {"User-Agent": "Mozilla/5.0 (compatible; shenghuo-rili/1.0)"}
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return r.read().decode("utf-8")


def fold(line):
    """RFC 5545 折行：每行不超过 75 字节"""
    b = line.encode("utf-8")
    if len(b) <= 75:
        return line
    out, cur, curlen = [], [], 0
    for ch in line:
        n = len(ch.encode("utf-8"))
        limit = 75 if not out else 74
        if curlen + n > limit:
            out.append("".join(cur))
            cur, curlen = [], 0
        cur.append(ch)
        curlen += n
    if cur:
        out.append("".join(cur))
    return "\r\n ".join(out)


def esc(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


# ---------------- 1. 法定节假日 ----------------
def build_holidays(stamp):
    lines, count = [], 0
    for y in YEARS:
        url = f"https://cdn.jsdelivr.net/gh/NateScarlet/holiday-cn@master/{y}.json"
        try:
            data = json.loads(fetch(url))
        except Exception as e:
            print(f"[WARN] {y} 节假日拉取失败：{e}")
            continue
        days = data.get("days", [])
        for item in days:
            date, name = item["date"], item["name"]
            off = item.get("isOffDay", True)
            dt = date.replace("-", "")
            summary = name if off else f"{name}（调休上班）"
            lines += [
                "BEGIN:VEVENT",
                f"UID:holiday-{date}-{'off' if off else 'work'}@shenghuo-rili",
                f"DTSTAMP:{stamp}",
                f"DTSTART;VALUE=DATE:{dt}",
                f"DTEND;VALUE=DATE:{dt}",
                f"SUMMARY:{esc(summary)}",
                "TRANSP:TRANSPARENT",
                "END:VEVENT",
            ]
            count += 1
        print(f"[OK] {y} 节假日 {len(days)} 条")
    return lines, count


# ---------------- 2. 节气 + 农历（解析现成 ics，只保留 VEVENT） ----------------
def build_from_ics(urls, prefix, stamp):
    lines, count = [], 0
    for url in urls:
        try:
            text = fetch(url)
        except Exception as e:
            print(f"[WARN] {url} 拉取失败：{e}")
            continue
        blocks = re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", text, re.S)
        keys = set()
        for b in blocks:
            b = re.sub(r"\r\n[ \t]", "", b)
            def get(k):
                m = re.search(rf"^{k}(?:;[^:]*)?:(.*)$", b, re.M)
                return m.group(1).strip() if m else None
            summary, dtstart = get("SUMMARY"), get("DTSTART")
            if not summary or not dtstart:
                continue
            m = re.search(r"VALUE=DATE[:;]?(\d{8})", dtstart) or re.search(r"(\d{8})", dtstart)
            if not m:
                continue
            day = m.group(1)
            key = (day, summary)
            if key in keys:
                continue
            keys.add(key)
            lines += [
                "BEGIN:VEVENT",
                f"UID:{prefix}-{day}-{count}@shenghuo-rili",
                f"DTSTAMP:{stamp}",
                f"DTSTART;VALUE=DATE:{day}",
                f"DTEND;VALUE=DATE:{day}",
                f"SUMMARY:{esc(summary)}",
                "TRANSP:TRANSPARENT",
                "END:VEVENT",
            ]
            count += 1
        print(f"[OK] {url} 解析 {len(blocks)} 块，采纳 {count} 条")
    return lines, count


# ---------------- 3. 天气（失败不影响主流程） ----------------
WMO = {0: "晴", 1: "晴间多云", 2: "多云", 3: "阴", 45: "雾", 48: "雾凇",
       51: "毛毛雨", 53: "小雨", 55: "中雨", 61: "小雨", 63: "中雨", 65: "大雨",
       66: "冻雨", 67: "冻雨", 71: "小雪", 73: "中雪", 75: "大雪", 77: "米雪",
       80: "阵雨", 81: "阵雨", 82: "强阵雨", 85: "阵雪", 86: "阵雪",
       95: "雷阵雨", 96: "雷阵雨伴冰雹", 99: "强雷阵雨伴冰雹"}


def build_weather(stamp):
    url = (f"https://api.open-meteo.com/v1/forecast?latitude={LAT}&longitude={LON}"
           "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
           "&timezone=Asia%2FShanghai&forecast_days=7")
    data = json.loads(fetch(url))
    d = data["daily"]
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//shenghuo-rili//weather//CN",
             f"X-WR-CALNAME:天气预报 · {CITY}", "X-WR-TIMEZONE:Asia/Shanghai",
             "CALSCALE:GREGORIAN", "METHOD:PUBLISH"]
    for i, day in enumerate(d["time"]):
        dt = day.replace("-", "")
        code = d["weather_code"][i]
        tmax, tmin = d["temperature_2m_max"][i], d["temperature_2m_min"][i]
        pop = d["precipitation_probability_max"][i]
        title = f"{CITY} {WMO.get(code, '未知')} {tmin}~{tmax}℃ 降水{pop}%"
        lines += ["BEGIN:VEVENT",
                  f"UID:weather-{CITY}-{day}@shenghuo-rili",
                  f"DTSTAMP:{stamp}",
                  f"DTSTART;VALUE=DATE:{dt}",
                  f"DTEND;VALUE=DATE:{dt}",
                  f"SUMMARY:{esc(title)}",
                  "TRANSP:TRANSPARENT",
                  "END:VEVENT"]
    lines.append("END:VCALENDAR")
    text = "\r\n".join(fold(x) for x in lines)
    open(os.path.join(OUT_DIR, "weather.ics"), "w", encoding="utf-8").write(text)
    print(f"[OK] 天气 {len(d['time'])} 天")


# ---------------- 主流程 ----------------
def main():
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    head = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//shenghuo-rili//all//CN",
            "X-WR-CALNAME:生活日历（节假日+节气+农历）", "X-WR-TIMEZONE:Asia/Shanghai",
            "CALSCALE:GREGORIAN", "METHOD:PUBLISH"]

    h_lines, h_n = build_holidays(stamp)
    l_lines, l_n = build_from_ics(
        ["https://cdn.jsdelivr.net/gh/YangH9/ChinaCalendar@master/cal_lunar.ics"], "lunar", stamp)
    s_lines, s_n = build_from_ics(
        ["https://cdn.jsdelivr.net/gh/YangH9/ChinaCalendar@master/cal_solarTerm.ics"], "term", stamp)

    body = head + sorted(h_lines + l_lines + s_lines, key=lambda x: x[5:13] if x.startswith("DTSTART") else "") \
        if False else head + h_lines + l_lines + s_lines + ["END:VCALENDAR"]

    text = "\r\n".join(fold(x) for x in body)
    open(os.path.join(OUT_DIR, "calendar.ics"), "w", encoding="utf-8").write(text)

    print(f"\n===== 汇总：节假日 {h_n} 条 / 农历 {l_n} 条 / 节气 {s_n} 条，共 {h_n+l_n+s_n} 条 =====")
    if h_n + l_n + s_n < 30:
        print("[FATAL] 数据量异常偏少，退出码置 1 以便工作流报红")
        raise SystemExit(1)

    try:
        build_weather(stamp)
    except Exception as e:
        print(f"[WARN] 天气生成失败（不影响主日历）：{e}")


if __name__ == "__main__":
    main()
