import sys

机器 = (x * x for x in range(10_000_000))  # 方括号改成圆括号
print("生成器占了", sys.getsizeof(机器), "字节")
