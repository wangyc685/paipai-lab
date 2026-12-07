"""检查 挑战.py：三道关卡（第 0 关规则与组件单测 + 第 1 关 案卷.txt 逐行比对 + 第 2 关隐藏多引号贪婪陷阱与边界关）。"""
import ast
import importlib.util
import inspect
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

CASE2 = """# 隐藏关卡：多引号贪婪陷阱 + 同分嫌疑人平局排序 + 边界时间戳 00:00 / 23:59
[00:00] 等级:高危 嫌疑人「乙蛇」111-2222 暗号"第一句"干扰"第二句" #AA-001
[23:59] 等级:高危 嫌疑人「甲猫」222-3333 暗号"压线" #BB-002
[05:59] 等级:普通 嫌疑人「丙狐」333-4444 暗号"清晨前" #CC-003
[06:00] 等级:高危 嫌疑人「甲猫」444-5555 暗号"天亮啦" #DD-004
[01:10] 等级:高危 嫌疑人「丙狐」555-6666 暗号"零点后" #EE-005
[12:30] 等级:普通 嫌疑人「丁鹿」666-7777 暗号"正午茶" #FF-006
[03:60] 等级:高危 嫌疑人「分钟错」777-8888 暗号"坏分钟" #GG-007
[02:00] 等级:高危 嫌疑人「缺暗号」888-9999 没有引号 #HH-008
"""

EXPECT2 = """破案线索板（高危优先 → 时间 → 嫌疑人 → 箱号）：
  [00:00·高危] 乙蛇 | 111-**** | 暗号「第一句」 | #AA-001 | 风险25
  [01:10·高危] 丙狐 | 555-**** | 暗号「零点后」 | #EE-005 | 风险25
  [06:00·高危] 甲猫 | 444-**** | 暗号「天亮啦」 | #DD-004 | 风险25
  [23:59·高危] 甲猫 | 222-**** | 暗号「压线」 | #BB-002 | 风险25
  [05:59·普通] 丙狐 | 333-**** | 暗号「清晨前」 | #CC-003 | 风险10
  [12:30·普通] 丁鹿 | 666-**** | 暗号「正午茶」 | #FF-006 | 风险10
嫌疑人风险榜： 甲猫(风险50)、丙狐(风险35)、乙蛇(风险25)、丁鹿(风险10)
头号嫌疑人：甲猫（累计风险 50，最早现身 06:00）
凌晨高危双料嫌疑： 丙狐、乙蛇
仅白天现身人员： 丁鹿、甲猫
引擎调用：排线索 1 次，排嫌疑人 1 次
拦截伪造坏行：2 行
"""


def check_rules(src: str) -> bool:
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        print("✗ 挑战.py 有语法错误：", e)
        return False

    imports = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            imports.update(a.name for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.module:
            imports.add(n.module)
    if "re" not in imports:
        print("✗ 没导入 re 模块！本集主角就是正则表达式 re 哦。")
        return False

    classes = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)}
    for cname in ("线索", "高危线索"):
        if cname not in classes:
            print(f"✗ 没找到 class {cname}。")
            return False

    funcs = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    for fname in ("记次", "读密信", "排线索", "排嫌疑人", "运行"):
        if fname not in funcs:
            print(f"✗ 没找到函数 {fname}。")
            return False

    if not any(isinstance(x, (ast.Yield, ast.YieldFrom)) for x in ast.walk(funcs["读密信"])):
        print("✗ 读密信() 里没有 yield！要求用生成器逐行流式读取。")
        return False

    if not any(isinstance(n, ast.Lambda) for n in ast.walk(tree)):
        print("✗ 没用到 lambda！排序规则请用 sorted(..., key=lambda ...)。")
        return False

    if not any(isinstance(n, ast.Try) for n in ast.walk(tree)):
        print("✗ 没找到 try/except（校验时间坏行需要异常处理）。")
        return False

    has_set = any(
        isinstance(n, (ast.Set, ast.SetComp))
        or (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "set")
        for n in ast.walk(tree)
    )
    if not has_set:
        print("✗ 没用到集合（set / 集合推导式）。请用集合交差集算「凌晨高危双料嫌疑」和「仅白天现身人员」。")
        return False

    code = "\n".join(l.split("#")[0] for l in src.splitlines())
    if "re.compile" not in code:
        print("✗ 没用到 re.compile()！请预编译正则 `模式`。")
        return False
    if "re.sub" not in code:
        print("✗ 没用到 re.sub()！请用 re.sub 给电话号码后四位打码。")
        return False
    if "期望输出" in code:
        print("✗ 不能偷看 期望输出.txt 哦。")
        return False
    if ".readlines(" in code or ".read(" in code:
        print("✗ 不能用 .read() 或 .readlines() 一次全读进内存，要逐行 for 行 in f。")
        return False
    return True


def check_units() -> bool:
    spec = importlib.util.spec_from_file_location("student_ep20", HERE / "挑战.py")
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception as e:
        print("✗ 导入 挑战.py 失败（请把主程序放在 if __name__ == '__main__': 下面）：", e)
        return False

    if not hasattr(mod, "模式") or not isinstance(mod.模式, re.Pattern):
        print("✗ 没找到预编译的正则对象 `模式 = re.compile(...)`。")
        return False

    # 1) 测试多引号懒惰匹配（贪婪 .* 会直接栽在这里！）
    sample = '[00:15] 等级:高危 嫌疑人「测试猫」留138-4521，暗号"第一句"和"第二句"，箱#KR-709'
    m = mod.模式.search(sample)
    if not m:
        print("✗ 你的 `模式` 没匹配到标准多引号样本行！")
        return False
    try:
        if m.group("暗号") != "第一句":
            print(f"✗ 贪婪陷阱踩坑！`暗号` 抓到了 {m.group('暗号')!r}，应该用懒惰 .*? 只抓第一个引号里的 '第一句'！")
            return False
    except IndexError:
        print("✗ 请给正则使用命名分组 (?P<时间>...) / (?P<暗号>...) 等！")
        return False

    # 2) 类继承、多态与 re.sub 脱敏单测
    if not issubclass(mod.高危线索, mod.线索):
        print("✗ 高危线索 必须继承自 线索。")
        return False
    try:
        c1 = mod.线索("14:00", "甲", "138-4521", "暗号A", "#AB-101")
        c2 = mod.高危线索("01:00", "乙", "139-8806", "暗号B", "#CD-202")
        if c1.风险分() != 10 or c2.风险分() != 25:
            print(f"✗ 风险分() 不对：普通={c1.风险分()}（应 10），高危={c2.风险分()}（应 25）。")
            return False
        if c1.脱敏电话() != "138-****":
            print(f"✗ 脱敏电话() 返回 {c1.脱敏电话()!r}，应为 '138-****'。")
            return False
        if c1.高危 is not False or c2.高危 is not True:
            print("✗ 线索.高危 应为 False，高危线索.高危 应为 True。")
            return False
    except Exception as e:
        print("✗ 线索 / 高危线索 单测报错：", e)
        return False

    # 3) @记次 装饰器单测
    try:
        @mod.记次
        def 加(a, b):
            return a + b

        if not hasattr(加, "统计") or 加.统计.get("次数") != 0:
            print("✗ @记次 装饰后的函数应自带 .统计 = {'次数': 0}。")
            return False
        if 加(2, 3) != 5 or 加(4, 5) != 9 or 加.统计.get("次数") != 2:
            print("✗ @记次 没正确转发返回值或累加次数。")
            return False
    except Exception as e:
        print("✗ @记次 单测失败：", e)
        return False

    # 4) 读密信 必须是生成器
    if not inspect.isgeneratorfunction(mod.读密信):
        print("✗ 读密信 必须是生成器函数（使用 yield）。")
        return False

    # 5) 排线索 / 排嫌疑人 不能修改原列表
    try:
        orig = [c1, c2]
        snap = list(orig)
        res = mod.排线索(orig)
        if orig != snap:
            print("✗ 排线索 不能原地修改传入列表！请用 sorted() 而不是 .sort()。")
            return False
        if [c.嫌疑人 for c in res] != ["乙", "甲"]:
            print("✗ 排线索 没把高危线索排到普通线索前面。")
            return False
        rank = mod.排嫌疑人(orig)
        if rank[0][0] != "乙":
            print("✗ 排嫌疑人 没把累计风险最高的嫌疑人排第一。")
            return False
    except Exception as e:
        print("✗ 排线索 / 排嫌疑人 单测报错：", e)
        return False

    print("✓ 第 0 关通过：正则懒惰命名分组 / 继承 / re.sub / @记次 / 生成器 / sorted 不改原列表 全部达标！")
    return True


def run_case(label: str, text: str, expect_text: str) -> bool:
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        shutil.copy(HERE / "挑战.py", tp / "挑战.py")
        (tp / "案卷.txt").write_text(text, encoding="utf-8")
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
    if not run_case("第 1 关（案卷.txt）", (HERE / "案卷.txt").read_text(encoding="utf-8"), (HERE / "期望输出.txt").read_text(encoding="utf-8")):
        sys.exit(1)
    if not run_case("第 2 关（隐藏多引号贪婪陷阱与边界关）", CASE2, EXPECT2):
        sys.exit(1)
    print("\n🎉 恭喜！三道关卡全部通过！去视频评论区晒出你的通关战绩吧（别剧透代码哦 😉）")


if __name__ == "__main__":
    main()
