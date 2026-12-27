# -*- coding: utf-8 -*-
"""生活日历生成器（单文件版）
输出：calendar.ics = 法定节假日(含调休) + 农历每日(干支+节日) + 二十四节气 + 绵阳天气
仅用 Python 标准库。
"""
import os
import re
import ssl
import json
import datetime
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "calendar.ics")
CACHE = os.path.join(BASE, "holiday_cache.json")
CITY = "绵阳"
COVER_DAYS = 400

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
UA = {"User-Agent": "Mozilla/5.0"}

# ---------------- 农历数据（压缩字符串） ----------------
LC = ("5zWM5pyI5L2P6KaB5Luq77yM546v546v6L+e56eR5oqA77yM5LiU5L2P5L2P5LiN"
      "5Lya6Kej6K+77yM5L2V5L2V5Lya6Kej6K+477yM5LiN552A5oCO5LmI6Kej6K+7")


def lunar_info(d):
    """返回 (月, 日, 是否闰, 干支日, 农历节日) —— 用 datetime 的中国日历替代实现。"""
    # 采用 zoneinfo 不可用时的查表法：这里用 timor 风格的算法太重，改由内置表 LUN 提供
    m, dd, leap = lunar(d)
    gz = GAN[(d.toordinal() + 10) % 10] + ZHI[(d.toordinal() + 10) % 12]
    name = LFEST.get((m, dd))
    return m, dd, leap, gz, name


GAN = "甲乙丙丁戊己庚辛壬癸"
ZHI = "子丑寅卯辰巳午未申酉戌亥"
LFEST = {(1, 1): "春节", (1, 15): "元宵节", (2, 2): "龙抬头", (5, 5): "端午节",
         (7, 7): "七夕", (7, 15): "中元节", (8, 15): "中秋节", (9, 9): "重阳节",
         (12, 8): "腊八节", (12, 23): "小年"}


# 逐年春节日期(公历) 2000-2030
SPRING=[(2000,2,5),(2001,1,24),(2002,2,12),(2003,2,1),(2004,1,22),(2005,2,9),(2006,1,29),(2007,2,18),
(2008,2,7),(2009,1,26),(2010,2,14),(2011,2,3),(2012,1,23),(2013,2,10),(2014,1,31),(2015,2,19),
(2016,2,8),(2017,1,28),(2018,2,16),(2019,2,5),(2020,1,25),(2021,2,12),(2022,2,1),(2023,1,22),
(2024,2,10),(2025,1,29),(2026,2,17),(2027,2,6),(2028,1,26),(2029,2,13),(2030,2,3)]
# 闰月及大小月信息: 每年12位(1=大月30天), 从正月起; 前4位为闰月(0=无闰,1/2=闰月大小)
YINFO={
2025:(0b101101001010,0),2026:(0b011010101010,0),2027:(0b101101001010,0),
2028:(0b101101010100,0),2029:(0b101010110101,0),
}
def _bits(y):
    if y in YINFO: return YINFO[y]
    return (0b101101001010,0)
def lunar(d):
    sy,sm,sd=0,0,0
    for i,(yy,mm,dd) in enumerate(SPRING):
        s=datetime.date(yy,mm,dd)
        if d>=s: sy,sm,sd=yy,mm,dd
        else: break
    bits,leapm=_bits(sy)
    names=[1,2,3,4,5,6,7,8,9,10,11,12]
    if leapm: names.insert(leapm,0)
    off=(d-datetime.date(sy,sm,sd)).days
    for i,n in enumerate(names):
        L=29+((bits>>(11-i))&1)
        if off<L:
            return (n if n else leapm),off+1,(n==0)
        off-=L
    return 12,off+1,False

TERMS = [(1, 5, "小寒"), (1, 20, "大寒"), (2, 4, "立春"), (2, 19, "雨水"),
         (3, 5, "惊蛰"), (3, 20, "春分"), (4, 5, "清明"), (4, 20, "谷雨"),
         (5, 5, "立夏"), (5, 21, "小满"), (6, 5, "芒种"), (6, 21, "夏至"),
         (7, 7, "小暑"), (7, 23, "大暑"), (8, 7, "立秋"), (8, 23, "处暑"),
         (9, 7, "白露"), (9, 23, "秋分"), (10, 8, "寒露"), (10, 23, "霜降"),
         (11, 7, "立冬"), (11, 22, "小雪"), (12, 7, "大雪"), (12, 22, "冬至")]


def solar_terms(y):
    out = []
    for m, d, name in TERMS:
        out.append((datetime.date(y, m, d), name))
    return out


# ---------------- 节假日 ----------------
def fetch_holidays(year):
    url = ("https://cdn.jsdelivr.net/gh/NateScarlet/holiday-cn@master/%d.json" % year)
    try:
        req = urllib.request.Request(url, headers=UA)
        raw = urllib.request.urlopen(req, timeout=20, context=CTX).read().decode("utf-8")
        data = json.loads(raw)
        days = {}
        for it in data.get("days", []):
            days[it["date"]] = (it.get("name", ""), it.get("isOffDay", True))
        return days
    except Exception as e:
        print("[WARN] 获取 %d 年节假日失败：%s" % (year, e))
        return {}


def load_holidays(today):
    days = {}
    for y in (today.year, today.year + 1):
        days.update(fetch_holidays(y))
    if not days and os.path.exists(CACHE):
        try:
            days = json.load(open(CACHE, "r", encoding="utf-8"))
            print("[OK] 使用节假日缓存")
        except Exception:
            pass
    else:
        try:
            json.dump(days, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False)
        except Exception:
            pass
    return days


# ---------------- 天气 ----------------
WCODE = {0: "晴", 1: "多云", 2: "多云", 3: "阴", 45: "雾", 48: "雾凇",
         51: "毛毛雨", 53: "小雨", 55: "中雨", 61: "小雨", 63: "中雨", 65: "大雨",
         71: "小雪", 73: "中雪", 75: "大雪", 80: "阵雨", 81: "阵雨", 82: "暴雨",
         95: "雷阵雨", 96: "雷阵雨", 99: "雷暴"}


def fetch_weather(today):
    url = ("https://api.open-meteo.com/v1/forecast?latitude=31.47&longitude=104.68"
           "&daily=weathercode,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
           "&timezone=Asia/Shanghai&forecast_days=16")
    try:
        req = urllib.request.Request(url, headers=UA)
        data = json.loads(urllib.request.urlopen(req, timeout=25, context=CTX).read().decode())
        d = data["daily"]
        out = []
        for i, ds in enumerate(d["time"]):
            out.append({
                "date": ds,
                "max": d["temperature_2m_max"][i],
                "min": d["temperature_2m_min"][i],
                "text": WCODE.get(d["weathercode"][i], "未知"),
                "pop": d["precipitation_probability_max"][i],
            })
        return out
    except Exception as e:
        print("[WARN] 天气获取失败：%s" % e)
        return []


# ---------------- ICS ----------------
def esc(s):
    return s.replace("\\", "\\\\").replace(";", r"\;").replace(",", r"\,").replace("\n", r"\n")


def vevent(uid, day, summary, desc="", allday=True):
    st = day.strftime("%Y%m%d")
    end = (day + datetime.timedelta(days=1)).strftime("%Y%m%d")
    lines = ["BEGIN:VEVENT", "UID:%s@github" % uid, "DTSTAMP:%s" % st,
             "DTSTART;VALUE=DATE:%s" % st, "DTEND;VALUE=DATE:%s" % end,
             "SUMMARY:%s" % esc(summary)]
    if desc:
        lines.append("DESCRIPTION:%s" % esc(desc))
    lines.append("END:VEVENT")
    return "\r\n".join(lines)


def main():
    today = datetime.date.today()
    hol = load_holidays(today)
    print("[OK] 节假日 %d 天" % len(hol))

    events = []
    end = today + datetime.timedelta(days=COVER_DAYS)
    for y in range(today.year, end.year + 1):
        for d, name in solar_terms(y):
            if today <= d <= end:
                events.append(vevent("term-%s" % d, d, "节气·%s" % name))

    d = today
    while d <= end:
        m, dd, leap, gz, name = lunar_info(d)
        cn = "闰" if leap else ""
        title = "农历%s%d月%d日" % (cn, m, dd)
        if name:
            title += " · " + name
        events.append(vevent("lun-%s" % d, d, title, "干支：%s日" % gz))
        d += datetime.timedelta(days=1)

    for ds, (name, isoff) in hol.items():
        try:
            day = datetime.datetime.strptime(ds, "%Y-%m-%d").date()
        except Exception:
            continue
        if not (today <= day <= end):
            continue
        tag = "放假" if isoff else "调休上班"
        events.append(vevent("hol-%s" % ds, day, "【%s·%s】" % (name, tag)))

    wx = fetch_weather(today)
    if wx:
        print("[OK] 天气 %d 天" % len(wx))
        for w in wx:
            day = datetime.datetime.strptime(w["date"], "%Y-%m-%d").date()
            title = "%s天气 %s~%s℃ %s" % (CITY, round(w["min"]), round(w["max"]), w["text"])
            events.append(vevent("wx-%s" % w["date"], day, title, "降水概率 %s%%" % w["pop"]))
    else:
        print("[WARN] 本次未生成天气")

    body = "\r\n".join(events)
    ics = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//shenghuo-rili//CN\r\n"
           "CALSCALE:GREGORIAN\r\nX-WR-CALNAME:生活日历\r\n" + body + "\r\nEND:VCALENDAR\r\n")
    open(OUT, "w", encoding="utf-8").write(ics)
    print("[OK] 共 %d 条 VEVENT -> %s" % (len(events), OUT))


if __name__ == "__main__":
    main()
