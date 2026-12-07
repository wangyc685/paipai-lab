"""检查 挑战.py：三道关卡（规则检查 + 三大装饰器与生成器独立单测 + 走法(38)限时 + 两份日志逐行比对）。"""
import ast
import importlib.util
import inspect
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent

REQ2 = """# 隐藏关卡：高压网关测试
14:00,甲,算楼梯,38
14:01,乙,查库存,燃料
14:02,甲,查库存,燃料
14:03,甲,算楼梯,38
14:04,甲,查库存,冷却液
14:05,丙,算楼梯,0
14:06,乙,算楼梯,38
14:07,乙,查库存,冷却液
14:08,乙,查库存,燃料
只有两段,123
14:09,,算楼梯,5
14:10,丙,查库存,滤芯
14:11,丙,算楼梯,15
14:12,丁,算楼梯,38
"""

EXPECT2 = """请求日志：
  [14:00] 甲 · 走法(38) = 7046319384
  [14:01] 乙 · 燃料 剩余 8 件
  [14:02] 甲 · 燃料 剩余 8 件
  [14:03] 甲 · 走法(38) = 7046319384
  [14:04] 甲 · 拦截（超过限流）
  [14:05] 丙 · 走法(0) = 1
  [14:06] 乙 · 走法(38) = 7046319384
  [14:07] 乙 · 冷却液 剩余 16 件
  [14:08] 乙 · 拦截（超过限流）
  [14:10] 丙 · 滤芯 剩余 0 件
  [14:11] 丙 · 走法(15) = 5768
  [14:12] 丁 · 走法(38) = 7046319384
用户成功数： 丁(1)、丙(3)、乙(3)、甲(3)
触发限流： 乙、甲
全程正常： 丁、丙
缓存统计：命中 75 次，未命中 39 次
网络重试：2 次
跳过坏行：2 行
"""


def check_rules(src):
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        print("✗ 挑战.py 有语法错误：", e)
        return False

    classes = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)}
    for cname in ("超频错误", "网关"):
        if cname not in classes:
            print(f"✗ 没找到 class {cname}。")
            return False

    funcs = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    for fname in ("记账本", "限流", "自动重试", "走法", "读请求"):
        if fname not in funcs:
            print(f"✗ 没找到函数 {fname}。")
            return False

    if not any(isinstance(x, (ast.Yield, ast.YieldFrom)) for x in ast.walk(funcs["读请求"])):
        print("✗ 读请求() 里没有 yield！要求用生成器逐行流式读取。")
        return False

    if not any(isinstance(n, ast.Try) for n in ast.walk(tree)):
        print("✗ 没找到 try/except（解析整数、自动重试与接单拦限流都需要）。")
        return False

    has_set = any(
        isinstance(n, (ast.Set, ast.SetComp))
        or (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "set")
        for n in ast.walk(tree)
    )
    if not has_set:
        print("✗ 没用到集合（set / 集合推导式）。用集合算「触发限流」和「全程正常」。")
        return False

    has_comp = any(isinstance(n, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)) for n in ast.walk(tree))
    if not has_comp:
        print("✗ 没用到推导式。")
        return False

    code = "\n".join(l.split("#")[0] for l in src.splitlines())
    if "期望输出" in code:
        print("✗ 不能偷看 期望输出.txt 哦。")
        return False
    if "lru_cache" in code or "functools" in code:
        print("✗ 这一关要求手写字典缓存 @记账本，不能借用 functools.cache / lru_cache 哦。")
        return False
    if ".readlines(" in code or ".read(" in code:
        print("✗ 不能用 .read() 或 .readlines() 一次全读进内存，要逐行 for 行 in f。")
        return False
    return True


def check_units():
    spec = importlib.util.spec_from_file_location("student_ep18", HERE / "挑战.py")
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception as e:
        print("✗ 导入 挑战.py 失败（请把主程序放进 if __name__ == '__main__': 下面）：", e)
        return False

    if not issubclass(mod.超频错误, Exception):
        print("✗ 超频错误 必须继承自 Exception。")
        return False

    # 1) 单测 @记账本
    calls = {"n": 0}

    @mod.记账本
    def sq(x):
        calls["n"] += 1
        return x * x

    if sq(5) != 25 or sq(5) != 25 or sq(6) != 36 or calls["n"] != 2:
        print("✗ @记账本 缓存行为不正确（同样参数不应重复执行原函数）。")
        return False
    if not hasattr(sq, "统计") or sq.统计.get("命中") != 1 or sq.统计.get("未命中") != 2:
        print("✗ @记账本 统计不对：调用 sq(5)、sq(5)、sq(6) 后应为 命中=1、未命中=2。")
        return False

    # 2) 单测 @限流(2)
    @mod.限流(2)
    def ping(用户, v):
        return f"{用户}:{v}"

    if ping("A", 1) != "A:1" or ping("A", 2) != "A:2" or ping("B", 1) != "B:1":
        print("✗ @限流(2) 正常调用返回值或按用户隔离计数不对。")
        return False
    try:
        ping("A", 3)
        print("✗ @限流(2) 第 3 次调用同一用户应该抛出 超频错误。")
        return False
    except mod.超频错误:
        pass

    # 3) 单测 @自动重试(3)
    flaky_n = {"n": 0}

    @mod.自动重试(3)
    def flaky():
        flaky_n["n"] += 1
        if flaky_n["n"] < 3:
            raise RuntimeError("临时抖动")
        return "OK"

    if flaky() != "OK" or not hasattr(flaky, "统计") or flaky.统计.get("重试") != 2:
        print("✗ @自动重试(3) 未正确重试或未统计 统计['重试']。")
        return False

    # 4) 单测 走法(38) 速度与正确性（防假缓存）
    t0 = time.perf_counter()
    ans38 = mod.走法(38)
    dt = time.perf_counter() - t0
    if ans38 != 7046319384:
        print(f"✗ 走法(38) 结果不对：你的={ans38}，应该=7046319384。")
        return False
    if dt > 0.5:
        print(f"✗ 走法(38) 用了 {dt:.2f} 秒，太慢了！请确认 @记账本 真的挂在 走法 上。")
        return False

    # 5) 单测 读请求 是真生成器
    bad = {"坏行": 0}
    g = mod.读请求(str(HERE / "请求.txt"), bad)
    if not inspect.isgenerator(g):
        print("✗ 读请求() 返回的不是生成器对象。")
        return False
    g.close()

    print(f"✓ 第 0 关（规则 + 三装饰器单测 + 走法(38) {dt * 1000:.2f}ms 秒出）通过")
    return True


def run_case(folder, text):
    shutil.copy(HERE / "挑战.py", folder / "挑战.py")
    (folder / "请求.txt").write_text(text, encoding="utf-8")
    return subprocess.run([sys.executable, "-X", "utf8", "挑战.py"], cwd=folder, capture_output=True, text=True, encoding="utf-8", timeout=20)


def compare(got, expect):
    g, e = got.strip().splitlines(), expect.strip().splitlines()
    for i in range(max(len(g), len(e))):
        a = g[i] if i < len(g) else "（没有这一行）"
        b = e[i] if i < len(e) else "（不该有这一行）"
        if a.rstrip() != b.rstrip():
            print(f"  第 {i + 1} 行不一样")
            print(f"    你的：{a}")
            print(f"    应该：{b}")
            return False
    return True


def main():
    src = (HERE / "挑战.py").read_text(encoding="utf-8")
    if not check_rules(src):
        sys.exit(1)
    if not check_units():
        sys.exit(1)

    expect1 = (HERE / "期望输出.txt").read_text(encoding="utf-8")
    for 关, (text, expect) in enumerate([((HERE / "请求.txt").read_text(encoding="utf-8"), expect1), (REQ2, EXPECT2)], 1):
        with tempfile.TemporaryDirectory() as t:
            p = run_case(Path(t), text)
        名 = "请求.txt" if 关 == 1 else "隐藏的高压网关日志（含 走法(38)）"
        if p.returncode != 0:
            last = p.stderr.strip().splitlines()[-1] if p.stderr.strip() else ""
            print(f"✗ 第 {关} 关（{名}）运行出错：", last)
            sys.exit(1)
        if compare(p.stdout, expect):
            print(f"✓ 第 {关} 关（{名}）通过")
        else:
            print(f"✗ 第 {关} 关（{名}）没通过")
            if 关 == 2:
                print("提示：第二关重点查 走法(0)=1、不存在商品返回 0 件、第 2 和第 5 次原始查库抖动重试、空用户名算坏行。")
            sys.exit(1)
    print("全部通过！三装饰器 + 流式防御网关终极挑战通关 🎉 来视频评论区报个到，先别贴代码，给别人留点思考的机会。")


if __name__ == "__main__":
    main()
