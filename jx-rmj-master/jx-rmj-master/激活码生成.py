import hmac
import hashlib
def get_activate_code(id: str):
    return hmac.new(id.encode(), b"jx_xmj",hashlib.md5).hexdigest()


id = input("请输入设备 ID：")
print("激活码：", get_activate_code(id))
# ade90a7fdc5bc8caf7fe9550ab7c1373
# c2e03c04db31a9ea3ab23a52d31fdbba

# 8c6824306f9a7aa28033d9c8e76d6de919a10fbc 设备ID：8c6824306f9a7aa28033d9c8e76d6de919a10fbc