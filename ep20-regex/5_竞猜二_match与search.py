"""主线第 20 集 · 演示 5：竞猜二 —— re.match 只焊死在第 0 格，re.search 才会整列搜到底！"""
import re

线索 = "保险箱密码：8848"
print("re.match ：", re.match(r"\d{4}", 线索))
print("re.search：", re.search(r"\d{4}", 线索).group())
