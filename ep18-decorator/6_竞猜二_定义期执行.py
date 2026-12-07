def 登记(fn):
    print("装上了:", fn.__name__)
    def 壳():
        print("运行了")
        return fn()
    return 壳

@登记
def 打招呼():
    print("你好")
