import time

次数_慢 = 0
def 慢斐波(n):
    global 次数_慢
    次数_慢 += 1
    if n <= 1:
        return n
    return 慢斐波(n - 1) + 慢斐波(n - 2)

t0 = time.perf_counter()
答1 = 慢斐波(38)
秒_慢 = time.perf_counter() - t0

def 记账本(fn):
    本子 = {}                           # 记住算过的答案
    def 壳(n):
        if n not in 本子:
            本子[n] = fn(n)             # 没算过才真的算
        return 本子[n]                  # 算过直接翻本子
    return 壳

次数_快 = 0
@记账本                                 # 只加这一行！下面一字未改
def 快斐波(n):
    global 次数_快
    次数_快 += 1
    if n <= 1:
        return n
    return 快斐波(n - 1) + 快斐波(n - 2)

t1 = time.perf_counter()
答2 = 快斐波(38)
秒_快 = time.perf_counter() - t1

print(f"没加装饰器：答={答1}，调用 {次数_慢:,} 次，用了 {秒_慢:.2f} 秒")
print(f"加 @记账本：答={答2}，调用 {次数_快:,} 次，用了 {秒_快:.6f} 秒")
print(f"提速约 {int(秒_慢 / max(秒_快, 1e-9)):,} 倍")
print(f"顺手算第 100 项：{快斐波(100)}")
