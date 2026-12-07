"""检查 挑战.py：三道关卡（第 0 关规则与组件独立单测 + 第 1 关 订单.txt 逐行比对 + 第 2 关隐藏同分边界关）。"""
import ast
import importlib.util
import inspect
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

ORD2 = """# 隐藏关卡：高压同分边界排单测试
H01,甲窑,普通,3,100,3,255,0,0
H02,乙窑,加急,3,100,3,0,255,0
H03,丙窑,加急,3,150,2,0,0,255
H04,甲窑,加急,1,50,4,255,255,0
H05,丁窑,普通,1,80,5,128,128,128
H06,颜色负值,普通,2,50,2,-1,10,10
H07,类型错了,超级,2,50,2,10,10,10
H08,丙窑,普通,3,75,4,0,255,255
H09,乙窑,普通,1,200,2,255,0,255
H10,零天数错,普通,0,50,2,20,30,40
"""

EXPECT2 = """窑炉排单（加急优先 → 截止天数 → 总价高 → 编号）：
  [H04·加急] 甲窑 | 1天内 | ¥240 | RGB(255, 255, 0)
  [H02·加急] 乙窑 | 3天内 | ¥360 | RGB(0, 255, 0)
  [H03·加急] 丙窑 | 3天内 | ¥360 | RGB(0, 0, 255)
  [H05·普通] 丁窑 | 1天内 | ¥400 | RGB(128, 128, 128)
  [H09·普通] 乙窑 | 1天内 | ¥400 | RGB(255, 0, 255)
  [H01·普通] 甲窑 | 3天内 | ¥300 | RGB(255, 0, 0)
  [H08·普通] 丙窑 | 3天内 | ¥300 | RGB(0, 255, 255)
釉色彩虹序： H05 → H01 → H04 → H02 → H08 → H03 → H09
客户消费榜： 乙窑(¥760)、丙窑(¥660)、甲窑(¥540)、丁窑(¥400)
最大单：H09（乙窑 ¥400）
最亮釉色：H09 RGB(255, 0, 255)
只下加急单客户： 无
只下普通单客户： 丁窑
调度调用：排单 1 次，排色卡 1 次
跳过坏行：3 行
"""


def check_rules(src: str) -> bool:
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        print("✗ 挑战.py 有语法错误：", e)
        return False

    classes = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)}
    for cname in ("订单", "加急订单"):
        if cname not in classes:
            print(f"✗ 没找到 class {cname}。")
            return False

    funcs = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    for fname in ("记次", "读订单", "排单", "排色卡", "运行"):
        if fname not in funcs:
            print(f"✗ 没找到函数 {fname}。")
            return False

    if not any(isinstance(x, (ast.Yield, ast.YieldFrom)) for x in ast.walk(funcs["读订单"])):
        print("✗ 读订单() 里没有 yield！要求用生成器逐行流式读取。")
        return False

    if not any(isinstance(n, ast.Lambda) for n in ast.walk(tree)):
        print("✗ 没用到 lambda！本集主角就是 sorted/max 搭配 key=lambda 哦。")
        return False

    if not any(isinstance(n, ast.Try) for n in ast.walk(tree)):
        print("✗ 没找到 try/except（解析整数坏行需要异常处理）。")
        return False

    has_set = any(
        isinstance(n, (ast.Set, ast.SetComp))
        or (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "set")
        for n in ast.walk(tree)
    )
    if not has_set:
        print("✗ 没用到集合（set / 集合推导式）。请用集合差集算「只下加急单客户」和「只下普通单客户」。")
        return False

    code = "\n".join(l.split("#")[0] for l in src.splitlines())
    if "期望输出" in code:
        print("✗ 不能偷看 期望输出.txt 哦。")
        return False
    if ".readlines(" in code or ".read(" in code:
        print("✗ 不能用 .read() 或 .readlines() 一次全读进内存，要逐行 for 行 in f。")
        return False
    return True


def check_units() -> bool:
    spec = importlib.util.spec_from_file_location("student_ep19", HERE / "挑战.py")
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception as e:
        print("✗ 导入 挑战.py 失败（请把主程序放在 if __name__ == '__main__': 下面）：", e)
        return False

    if not issubclass(mod.加急订单, mod.订单):
        print("✗ 加急订单 必须继承自 订单。")
        return False

    # 1) 继承与多态单测
    try:
        o1 = mod.订单("T1", "测试", 3, 50, 4, (10, 20, 30))
        o2 = mod.加急订单("T2", "测试", 3, 50, 4, (200, 10, 10))
        if o1.总价() != 200 or o2.总价() != 240:
            print(f"✗ 总价() 计算不对：普通={o1.总价()}（应 200），加急={o2.总价()}（应 240）。")
            return False
        if o1.加急 is not False or o2.加急 is not True:
            print("✗ 订单.加急 应为 False，加急订单.加急 应为 True。")
            return False
    except Exception as e:
        print("✗ 订单 / 加急订单 初始化或方法报错：", e)
        return False

    # 2) @记次 装饰器单测
    try:
        @mod.记次
        def 加(a, b):
            return a + b

        if not hasattr(加, "统计") or 加.统计.get("次数") != 0:
            print("✗ @记次 装饰后的函数应自带 .统计 = {'次数': 0}。")
            return False
        if 加(2, 3) != 5 or 加(4, 5) != 9 or 加.统计.get("次数") != 2:
            print("✗ @记次 没正确转发返回值或没正确累加统计次数。")
            return False
    except Exception as e:
        print("✗ @记次 单测失败：", e)
        return False

    # 3) 读订单 必须是真正的生成器函数
    if not inspect.isgeneratorfunction(mod.读订单):
        print("✗ 读订单 必须是生成器函数（使用 yield）。")
        return False

    # 4) 排单 / 排色卡 必须返回新列表且不修改原列表
    try:
        orig = [o1, o2]
        snap = list(orig)
        res1 = mod.排单(orig)
        res2 = mod.排色卡(orig)
        if orig != snap:
            print("✗ 排单 / 排色卡 不能原地修改传入的订单列表！请用 sorted() 而不是 .sort()。")
            return False
        if [o.编号 for o in res1] != ["T2", "T1"]:
            print("✗ 排单 没把加急订单 T2 排到普通订单 T1 前面。")
            return False
        if len(res2) != 2:
            print("✗ 排色卡 返回长度不对。")
            return False
    except Exception as e:
        print("✗ 排单 / 排色卡 单测报错：", e)
        return False

    print("✓ 第 0 关通过：规则检查 + 类继承 / @记次 / 生成器 / sorted 不改原列表 全部达标！")
    return True


def run_case(label: str, ord_text: str, expect_text: str) -> bool:
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        shutil.copy(HERE / "挑战.py", tp / "挑战.py")
        (tp / "订单.txt").write_text(ord_text, encoding="utf-8")
        p = subprocess.run(
            [sys.executable, "-X", "utf8", "挑战.py"],
            cwd=tp,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=10,
        )
        if p.returncode != 0:
            print(f"✗ {label} 运行报错：\n{p.stderr}")
            return False
        got = p.stdout.replace("\r\n", "\n").strip()
        exp = expect_text.replace("\r\n", "\n").strip()
        if got != exp:
            print(f"✗ {label} 输出与期望不一致：")
            gl, el = got.splitlines(), exp.splitlines()
            for i in range(max(len(gl), len(el))):
                a = gl[i] if i < len(gl) else "<缺少>"
                b = el[i] if i < len(el) else "<多余>"
                if a != b:
                    print(f"  第 {i + 1} 行：\n    你的：{a}\n    期望：{b}")
                    break
            return False
    print(f"✓ {label} 通过！")
    return True


def main():
    target = HERE / "挑战.py"
    if not target.exists():
        print("✗ 没找到 挑战.py")
        sys.exit(1)
    src = target.read_text(encoding="utf-8")
    if not check_rules(src):
        sys.exit(1)
    if not check_units():
        sys.exit(1)
    if not run_case("第 1 关（订单.txt）", (HERE / "订单.txt").read_text(encoding="utf-8"), (HERE / "期望输出.txt").read_text(encoding="utf-8")):
        sys.exit(1)
    if not run_case("第 2 关（隐藏同分边界关）", ORD2, EXPECT2):
        sys.exit(1)
    print("\n🎉 恭喜！三道关卡全部通过！去视频评论区报个到吧（别剧透代码哦 😉）")


if __name__ == "__main__":
    main()
