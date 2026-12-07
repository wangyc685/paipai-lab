import time

def 计时(原函数):
    def 壳():
        t0 = time.perf_counter()
        原函数()                         # 原封不动跑原来的
        print(f"用了 {time.perf_counter() - t0:.2f} 秒")
    return 壳

def 泡奶茶():
    time.sleep(0.15)
    print("奶茶好啦！")

泡奶茶 = 计时(泡奶茶)                    # 套上一层滤镜
泡奶茶()
