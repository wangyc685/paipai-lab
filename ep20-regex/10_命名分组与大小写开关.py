"""主线第 20 集 · 演示 10：(?P<名>...) 命名分组直出字典 + re.compile + flags=re.I 忽略大小写！"""
import re

档案 = "21:05 嫌疑人[灰狐] 现身 #B04"
模式 = re.compile(r"(?P<时间>\d{2}:\d{2}) 嫌疑人\[(?P<人>.+?)\] 现身 (?P<箱号>#[A-Z]\d{2})")
print("秒变字典：", 模式.search(档案).groupdict())

招牌 = "Python、PYTHON、python 全都抓！"
print("大小写通吃：", re.findall(r"python", 招牌, flags=re.I))
