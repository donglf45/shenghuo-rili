# 生活日历 · 全功能版

## 覆盖内容
| 文件 | 内容 | 更新频率 |
|---|---|---|
| calendar.ics | 法定节假日+调休（2026/2027）+ 农历节日（春节/端午/中秋/腊八…）+ 二十四节气 + 每日黄历宜忌 + 历史上的今天 | 每天 00:00（北京时间）自动重跑 |
| weather.ics | 绵阳未来 16 天天气（最高/最低温、天气现象） | 同上，每天刷新 |

## 上传步骤
1. 把本文件夹里的内容（含 `.github` 隐藏文件夹）**全部拖进**仓库 `shenghuo-rili` 根目录
2. 删掉旧的 `holiday_source.py`、`gen_all.py`（已被 calendar_generator.py 取代）
3. Actions → 「更新生活日历并发布」→ 运行工作流 → 等绿勾
4. 手机删掉旧订阅，重新添加：
   - 主日历：https://donglf45.github.io/shenghuo-rili/calendar.ics
   - 天气：https://donglf45.github.io/shenghuo-rili/weather.ics

## 改城市
打开 `calendar_generator.py`，改最上面两行：
CITY = "绵阳"
LAT, LON = 31.47, 104.68

## 验证
搜「春节（调休上班）」「立春」「腊月初八」「宜嫁娶」——这几条苹果自带日历不会有，搜到即成功。
