# -*- coding: utf-8 -*-
"""节假日数据源：优先在线获取，失败时回退到本地缓存"""
import json, os, urllib.request

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "holiday_cache.json")
API = "https://timor.tech/api/holiday/year/{year}"

def get_holidays(year):
    url = API.format(year=year)
    try:
        with urllib.request.urlopen(url, timeout=15) as r:
            data = json.loads(r.read().decode("utf-8"))
        result = []
        for day, info in data.get("holiday", {}).items():
            result.append({"date": day, "name": info.get("name", ""), "uid": f"{year}-{day}"})
        return result
    except Exception:
        if os.path.exists(CACHE):
            with open(CACHE, encoding="utf-8") as f:
                return json.load(f).get("events", [])
        return []
