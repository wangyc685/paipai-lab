"""主线第 20 集 · 演示 2：换个门牌什么都能吸！\d+ / \d{2}:\d{2} / [A-Z]\d+"""
import re

纸条 = "特工A07在23:45带走3把钥匙、12颗宝石，密码#K9"
print("所有数字串：", re.findall(r"\d+", 纸条))
print("时间格式：  ", re.findall(r"\d{2}:\d{2}", 纸条))
print("大写加数字：", re.findall(r"[A-Z]\d+", 纸条))
