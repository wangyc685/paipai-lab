import colorsys
import random

random.seed(19)
彩铅 = []
for _ in range(400):
    h = random.random()
    s = random.uniform(0.64, 0.72)
    v = random.uniform(0.84, 0.90)
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    彩铅.append((round(r * 255), round(g * 255), round(b * 255)))

# 直接 sorted(彩铅)：按 R→G→B 硬排，色带全断了
硬排 = sorted(彩铅)

# 一行 key=lambda：换上 HSV 色相尺，瞬间排成 360° 顺滑彩虹轮！
彩虹 = sorted(彩铅, key=lambda c: colorsys.rgb_to_hsv(c[0] / 255, c[1] / 255, c[2] / 255))


def 色差跳变(序列):
    总 = 0.0
    for a, b in zip(序列, 序列[1:]):
        总 += ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2) ** 0.5
    return 总


print(f"一共 {len(彩铅)} 支随机彩铅")
print(f"乱序相邻色差：{色差跳变(彩铅):,.0f}")
print(f"直接 RGB 硬排：{色差跳变(硬排):,.0f}")
print(f"一行 HSV 彩虹：{色差跳变(彩虹):,.0f}")
