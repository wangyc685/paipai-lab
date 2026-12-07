"""检查 挑战.py：三道关卡（规则检查 + 真·惰性生成器抽检 + 两份日志输出比对）。"""
import ast
import importlib.util
import inspect
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

LOG2 = """# 隐藏关卡：深空探测器日志
12:00,核电池,79.9
12:01,核电池,80.0
12:02,核电池,80.0
12:03,核电池,80.0
12:04,核电池,91.0
12:05,天线,30.2
12:06,天线,85.0
12:07,天线,86.0
12:08,天线,79.0
12:09,天线,88.0
12:10,天线,89.0
缺温度,90.0
12:11,导航仪,abc
12:12,导航仪,500.1
12:13,导航仪,-100.0
12:14,导航仪,45.0
12:15,,82.0
12:16,反应堆,82.0
12:17,反应堆,84.0
12:18,反应堆,86.0
12:19,反应堆,70.0
12:20,反应堆,81.0
12:21,反应堆,82.0
12:22,反应堆,83.0
"""

EXPECT2 = """高温警报：
  [12:03] 核电池 连续3次高温，近3次均温 80.0℃
  [12:18] 反应堆 连续3次高温，近3次均温 84.0℃
  [12:22] 反应堆 连续3次高温，近3次均温 82.0℃
设备汇总：
  反应堆：7次，均温 81.1℃，最高 86.0℃(12:18)，警报 2次
  天线：6次，均温 76.2℃，最高 89.0℃(12:10)，警报 0次
  导航仪：2次，均温 -27.5℃，最高 45.0℃(12:14)，警报 0次
  核电池：5次，均温 82.2℃，最高 91.0℃(12:04)，警报 1次
报警过的设备： 反应堆(2)、核电池(1)
全程安全设备： 天线、导航仪
跳过坏行：4 行
"""


def check_rules(src):
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        print("✗ 挑战.py 有语法错误：", e)
        return False

    classes = {n.name for n in ast.walk(tree) if isinstance(n, ast.ClassDef)}
    if "设备档案" not in classes:
        print("✗ 没找到 class 设备档案。要求：定义 class 设备档案。")
        return False

    funcs = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    for name in ("读行", "解析", "查高温警报"):
        if name not in funcs:
            print(f"✗ 没找到函数 {name}。要求搭出 读行 → 解析 → 查高温警报 三级生成器流水线。")
            return False
        has_yield = any(isinstance(x, (ast.Yield, ast.YieldFrom)) for x in ast.walk(funcs[name]))
        if not has_yield:
            print(f"✗ 函数 {name} 里没有 yield！这一集要求写真正的生成器，不能先把结果装进列表再 return。")
            return False

    if not any(isinstance(n, ast.Try) for n in ast.walk(tree)):
        print("✗ 没找到 try/except。解析温度时要用 try/except 接住坏数据。")
        return False

    has_set = any(
        isinstance(n, (ast.Set, ast.SetComp))
        or (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "set")
        for n in ast.walk(tree)
    )
    if not has_set:
        print("✗ 没用到集合（set / 集合推导式）。用集合算「报警过的设备」和「全程安全设备」。")
        return False

    has_comp = any(isinstance(n, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)) for n in ast.walk(tree))
    if not has_comp:
        print("✗ 没用到推导式或生成器表达式（第 16、17 集的本事要派上用场）。")
        return False

    code = "\n".join(l.split("#")[0] for l in src.splitlines())
    if "期望输出" in code:
        print("✗ 不能偷看 期望输出.txt 哦。")
        return False
    if ".readlines(" in code or ".read(" in code:
        print("✗ 不能用 .read() 或 .readlines() 一次把整个文件读进内存，要逐行 for 行 in f。")
        return False
    return True


def check_laziness():
    """直接导入 挑战.py，把无穷/计数流喂给 读行、解析、查高温警报，验证真正的惰性求值！"""
    spec = importlib.util.spec_from_file_location("student_ep17", HERE / "挑战.py")
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception as e:
        print("✗ 导入 挑战.py 失败（请把主程序放进 if __name__ == '__main__': 下面）：", e)
        return False

    g1 = mod.读行(str(HERE / "传感日志.txt"))
    if not inspect.isgenerator(g1):
        print("✗ 读行() 返回的不是生成器对象。")
        return False
    first_line = next(g1)
    if not isinstance(first_line, str) or first_line.startswith("#") or not first_line:
        print("✗ 读行() 第一条应该跳过注释和空行，返回有效数据行。")
        return False
    g1.close()

    pulled = {"n": 0}

    def infinite_lines():
        while True:
            pulled["n"] += 1
            yield f"00:{pulled['n']:02d},探针,85.0"

    stat = {"坏行": 0}
    book = {}
    g2 = mod.解析(infinite_lines(), stat)
    if not inspect.isgenerator(g2):
        print("✗ 解析() 返回的不是生成器对象。")
        return False
    g3 = mod.查高温警报(g2, book)
    if not inspect.isgenerator(g3):
        print("✗ 查高温警报() 返回的不是生成器对象。")
        return False

    if pulled["n"] != 0:
        print("✗ 还没调用 next() 就开始拉上游数据了！生成器应该是惰性的。")
        return False

    alert = next(g3)
    if pulled["n"] != 3:
        print(f"✗ 连续 3 次高温才需要拉 3 条数据，但你的管道拉了 {pulled['n']} 条（不能提前缓存整条流）。")
        return False
    if alert[1] != "探针":
        print("✗ 查高温警报() 产出格式不对，应该是 (时刻, 设备, 近3次均温)。")
        return False
    g3.close()
    print("✓ 第 0 关（规则 + 真·惰性无穷流实测）通过")
    return True


def run_case(folder, text):
    shutil.copy(HERE / "挑战.py", folder / "挑战.py")
    (folder / "传感日志.txt").write_text(text, encoding="utf-8")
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
    if not check_laziness():
        sys.exit(1)

    expect1 = (HERE / "期望输出.txt").read_text(encoding="utf-8")
    for 关, (text, expect) in enumerate([((HERE / "传感日志.txt").read_text(encoding="utf-8"), expect1), (LOG2, EXPECT2)], 1):
        with tempfile.TemporaryDirectory() as t:
            p = run_case(Path(t), text)
        名 = "传感日志.txt" if 关 == 1 else "隐藏的深空探测器日志"
        if p.returncode != 0:
            last = p.stderr.strip().splitlines()[-1] if p.stderr.strip() else ""
            print(f"✗ 第 {关} 关（{名}）运行出错：", last)
            sys.exit(1)
        if compare(p.stdout, expect):
            print(f"✓ 第 {关} 关（{名}）通过")
        else:
            print(f"✗ 第 {关} 关（{名}）没通过")
            if 关 == 2:
                print("提示：第二关重点查边界值（刚好 80.0℃、-100.0℃ 合法、500.1℃ 超界、空设备名、连续 4 次只报一次）。")
            sys.exit(1)
    print("全部通过！三级流式生成器管道挑战完成 🎉 来视频评论区报个到，先别贴代码，给别人留点思考的机会。")


if __name__ == "__main__":
    main()
