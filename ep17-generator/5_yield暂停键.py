def 斐波那契():
    a, b = 1, 1
    while True:              # 死循环？不爆！
        yield a              # 交出 a，原地暂停
        a, b = b, a + b      # 下次从这行接着算

g = 斐波那契()
for _ in range(10):
    print(next(g), end=" ")
print()
