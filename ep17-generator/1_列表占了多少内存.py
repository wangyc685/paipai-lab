import sys

大表 = [x * x for x in range(10_000_000)]
print("列表占了", sys.getsizeof(大表), "字节")
