import time

def 泡奶茶():
    t0 = time.perf_counter()            # 到处都要抄一遍
    time.sleep(0.15)
    print("奶茶好啦！")
    print(f"用了 {time.perf_counter() - t0:.2f} 秒")

def 烤蛋挞():
    t0 = time.perf_counter()            # 又抄一遍…
    time.sleep(0.25)
    print("蛋挞出炉！")
    print(f"用了 {time.perf_counter() - t0:.2f} 秒")

泡奶茶()
烤蛋挞()
