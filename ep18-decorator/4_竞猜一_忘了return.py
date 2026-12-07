def 打印壳(fn):
    def 壳(x):
        print("准备算")
        fn(x)                           # 注意这一行！
    return 壳

@打印壳
def 翻倍(x):
    return x * 2

print(翻倍(5))
