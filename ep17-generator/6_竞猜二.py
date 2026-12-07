def 倒数(n):
    print("开始")
    while n > 0:
        yield n
        n -= 1

g = 倒数(3)
