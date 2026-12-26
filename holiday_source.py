# -*- coding: utf-8 -*-
"""节假日数据源：优先在线获取（CDN 优先），失败回退本地缓存 / 内置数据"""
import json, os, urllib.request

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "holiday_cache.json")
SOURCES = [
    "https://cdn.jsdelivr.net/gh/NateScarlet/holiday-cn@master/{year}.json",
    "https://raw.githubusercontent.com/NateScarlet/holiday-cn/master/{year}.json",
]

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}

BUILTIN = {
    "2027": [
        {"date": "2027-01-01", "name": "元旦", "isOffDay": True},
        {"date": "2027-01-02", "name": "元旦", "isOffDay": True},
        {"date": "2027-01-03", "name": "元旦", "isOffDay": True},
        {"date": "2027-01-31", "name": "春节（调休上班）", "isOffDay": False},
        {"date": "2027-02-05", "name": "春节", "isOffDay": True},
        {"date": "2027-02-06", "name": "春节", "isOffDay": True},
        {"date": "2027-02-07", "name": "春节", "isOffDay": True},
        {"date": "2027-02-08", "name": "春节", "isOffDay": True},
        {"date": "2027-02-09", "name": "春节", "isOffDay": True},
        {"date": "2027-02-10", "name": "春节", "isOffDay": True},
        {"date": "2027-02-11", "name": "春节", "isOffDay": True},
        {"date": "2027-02-12", "name": "春节", "isOffDay": True},
        {"date": "2027-02-13", "name": "春节", "isOffDay": True},
        {"date": "2027-02-14", "name": "春节（调休上班）", "isOffDay": False},
        {"date": "2027-04-03", "name": "清明节", "isOffDay": True},
        {"date": "2027-04-04", "name": "清明节", "isOffDay": True},
        {"date": "2027-04-05", "name": "清明节", "isOffDay": True},
        {"date": "2027-05-01", "name": "劳动节", "isOffDay": True},
        {"date": "2027-05-02", "name": "劳动节", "isOffDay": True},
        {"date": "2027-05-03", "name": "劳动节", "isOffDay": True},
        {"date": "2027-05-04", "name": "劳动节", "isOffDay": True},
        {"date": "2027-05-05", "name": "劳动节", "isOffDay": True},
        {"date": "2027-05-08", "name": "劳动节（调休上班）", "isOffDay": False},
        {"date": "2027-06-09", "name": "端午节", "isOffDay": True},
        {"date": "2027-09-15", "name": "中秋节", "isOffDay": True},
        {"date": "2027-09-26", "name": "国庆节（调休上班）", "isOffDay": False},
        {"date": "2027-10-01", "name": "国庆节", "isOffDay": True},
        {"date": "2027-10-02", "name": "国庆节", "isOffDay": True},
        {"date": "2027-10-03", "name": "国庆节", "isOffDay": True},
        {"date": "2027-10-04", "name": "国庆节", "isOffDay": True},
        {"date": "2027-10-05", "name": "国庆节", "isOffDay": True},
        {"date": "2027-10-06", "name": "国庆节", "isOffDay": True},
        {"date": "2027-10-07", "name": "国庆节", "isOffDay": True},
        {"date": "2027-10-09", "name": "国庆节（调休上班）", "isOffDay": False},
    ],
}


def _parse(payload):
    result = []
    for item in payload.get("days", []):
        name = item.get("name", "")
        if not item.get("isOffDay", True):
            name = "%s（调休上班）" % name
        result.append({"date": item.get("date", ""), "name": name,
                       "isOffDay": item.get("isOffDay", True)})
    return [x for x in result if x["date"]]


def get_holidays(year):
    for tpl in SOURCES:
        url = tpl.format(year=year)
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=15) as r:
                payload = json.loads(r.read().decode("utf-8"))
            result = _parse(payload)
            if result:
                try:
                    with open(CACHE, "w", encoding="utf-8") as f:
                        json.dump({"year": year, "events": result}, f, ensure_ascii=False)
                except Exception:
                    pass
                print("[OK] 数据源：%s（%d 条）" % (url, len(result)))
                return result
        except Exception as e:
            print("[跳过] %s -> %s" % (url, e))

    if os.path.exists(CACHE):
        try:
            with open(CACHE, encoding="utf-8") as f:
                return json.load(f).get("events", [])
        except Exception:
            pass

    print("[兜底] 使用内置节假日数据")
    return BUILTIN.get(str(year), [])


if __name__ == "__main__":
    ev = get_holidays(2027)
    print("events:", len(ev))
    for e in ev[:5]:
        print(e)
