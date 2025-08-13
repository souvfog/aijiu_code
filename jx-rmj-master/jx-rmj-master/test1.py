import os

# Windows 系统（路径分隔符为 \）
temp_path = 'E:/aijiu_code/jx-rmj-master/jx-rmj-master/test_data/souvfog/悬灸/考试/2025-07-04 09-49-57/悬灸.csv'
path_parts=[]
now=True
while temp_path:
    temp_path,b=os.path.split(temp_path)
    if b=='':
        break
    print("temp:",temp_path)
    print("b:",b)

# while temp_path:
#     temp_path, part = os.path.split(temp_path)
#     print("1:", temp_path)
#     print("2:", part)
#     if part:  # 避免添加空字符串（处理根目录情况）
#         path_parts.append(part)
# # 反转列表，得到从根目录到文件名的顺序
# path_parts = path_parts[::-1]
#
# # 提取倒数前两个名称（注意：列表索引从0开始）
# if len(path_parts) >= 2:
#     second_last = path_parts[-2]  # 倒数第二个
#     last = path_parts[-1]  # 最后一个
#     print("倒数第二个名称：", second_last)  # 2025-06-24 14-59-30
#     print("最后一个名称：", last)  # 悬灸.csv
