#!/bin/bash
cd "$(dirname "$0")"
pip install -r requirements.txt
python calendar_gen.py
echo "生成完成，请把 calendar.ics 发到 iPhone 打开"
read
