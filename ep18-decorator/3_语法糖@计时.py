import time

def 计时(原函数):
    def 壳(*args):
        t0 = time.perf_counter()
        结果 = 原函数(*args)
        print(f"{原函数.__name__} 用了 {time.perf_counter() - t0:.2f} 秒")
        return 结果
    return 壳

@计时                                   # 等价于 泡奶茶 = 计时(泡奶茶)
def 泡奶茶():
    time.sleep(0.15)
    print("奶茶好啦！")

@计时
def 烤蛋挞():
    time.sleep(0.25)
    print("蛋挞出炉！")

泡奶茶()
烤蛋挞()
