"""主线第 20 集 · 演示 6（高潮）：10,000 字星空字符长河，一行正则 0.23 毫秒抓出全部 18 条真线索！"""
import random
import re
import time

CLUE_ITEMS = [
    ("电话", "138-4521"), ("箱号", "#KR-709"), ("时间", "23:15"),
    ("电话", "139-8806"), ("箱号", "#BX-314"), ("时间", "00:42"),
    ("电话", "152-6619"), ("箱号", "#MT-882"), ("时间", "01:18"),
    ("电话", "186-2047"), ("箱号", "#VN-501"), ("时间", "02:30"),
    ("电话", "177-9310"), ("箱号", "#QZ-648"), ("时间", "03:05"),
    ("电话", "135-7742"), ("箱号", "#LP-920"), ("时间", "04:50"),
]


def 生成万字星河():
    rng = random.Random(20)
    noise_chars = list("abcdefghjkmnpqrstuvwxyz~+*=?/|^._~")
    decoys = ["99-12", "12-345", "#A-12", "9:5", "AB-99", "#x1-20"]
    buf = [rng.choice(noise_chars) for _ in range(10000)]

    rows = [5, 10, 15, 21, 26, 31, 37, 42, 47, 53, 58, 63, 69, 74, 79, 85, 90, 95]
    cols = [14, 58, 82, 24, 68, 12, 46, 84, 30, 62, 18, 76, 40, 86, 20, 56, 74, 34]
    placed_pos = []
    for (_, text), r, c in zip(CLUE_ITEMS, rows, cols):
        pos = r * 100 + c
        buf[pos - 1] = " "
        for j, ch in enumerate(text):
            buf[pos + j] = ch
        buf[pos + len(text)] = " "
        placed_pos.append(pos)

    for i in range(14):
        pos = ((i * 7 + 3) % 96 + 2) * 100 + ((i * 19 + 7) % 82 + 4)
        if any(abs(pos - p) < 16 for p in placed_pos):
            continue
        dec = decoys[i % len(decoys)]
        buf[pos - 1] = " "
        for j, ch in enumerate(dec):
            buf[pos + j] = ch
        buf[pos + len(dec)] = " "

    return "".join(buf)


万字档案 = 生成万字星河()
模式 = re.compile(r"\d{3}-\d{4}|#[A-Z]{2}-\d{3}|\d{2}:\d{2}")

t0 = time.perf_counter()
for _ in range(200):
    真线索 = 模式.findall(万字档案)
耗时毫秒 = (time.perf_counter() - t0) / 200 * 1000

print(f"扫描字数：{len(万字档案):,} 字")
print(f"揪出真线索：{len(真线索)} 条")
print(f"实测平均耗时：{耗时毫秒:.2f} 毫秒（不到千分之一秒！）")
print("全部 18 条真线索：", 真线索)
