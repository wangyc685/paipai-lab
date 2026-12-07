"""主线第 20 集 · 演示 9：re.split 多分隔符激光一刀切 + re.sub 联动第 19 集 lambda 动态翻倍！"""
import re

菜单 = "苹果, 香蕉;橘子 | 葡萄"
print("一刀切开：", re.split(r"\s*[,;|]\s*", 菜单))

价单 = "苹果10元 香蕉25元 蓝莓40元"
翻倍 = re.sub(r"\d+", lambda m: str(int(m.group()) * 2), 价单)
print("翻倍出洞：", 翻倍)
