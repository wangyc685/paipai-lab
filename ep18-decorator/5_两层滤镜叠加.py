def 外层(fn):
    def 壳():
        print("[外层 进]")
        fn()
        print("[外层 出]")
    return 壳

def 内层(fn):
    def 壳():
        print("  [内层 进]")
        fn()
        print("  [内层 出]")
    return 壳

@外层                                   # 最先进入，最后出来
@内层                                   # 贴着原函数
def 拍照():
    print("    咔嚓！")

拍照()
