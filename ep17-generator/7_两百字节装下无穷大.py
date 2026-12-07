import sys

def 斐波那契():
    a, b = 1, 1
    while True:
        yield a
        a, b = b, a + b

g = 斐波那契()
for _ in range(100):
    数 = next(g)
print("第 100 个：", 数)
print("机器大小：", sys.getsizeof(g), "字节")

# 管道串联：从无穷多个里只接偶数，取前 8 个
偶数 = (x for x in 斐波那契() if x % 2 == 0)
print("前 8 个偶数：", [next(偶数) for _ in range(8)])
