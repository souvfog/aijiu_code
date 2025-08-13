# coding=utf-8
"""
创建和导入csv文件
"""
import os
import shutil
import pandas as pd
from Trace_Record import distance_to_camera
from share import ShareInfo

KNOWN_WIDTH = 2.8


# 该类同Menu0.py中的Useradmin类相似，Useradmin类对user.csv表操作，本类对type.csv操作，针对灸法信息
class Exam_type():

    # 参数：灸法信息表路径，即type.csv表的路径
    def __init__(self, filePath):
        super(Exam_type, self).__init__()
        self.filePath = filePath

    def init_exam(self):  # 初始化
        get_data = {"typename": ["手法名称"], "description": ["手法描述"], "examtime": ["考试时长"]}
        df1 = pd.DataFrame(data=get_data)
        df1.to_csv(self.filePath, index=False, header=False)

    def insert_time(self, typename, typetime):
        data_info = pd.read_csv(self.filePath)
        ShareInfo.logger.info('科目信息\n{}'.format(data_info))

        index = self.find_exam(typename)  # index就是第几行,列为2
        ShareInfo.logger.info('科目所在行号{}'.format(index))
        if index != None:
            data_info.at[index, "考试时长"] = typetime
            self.init_exam()
            data_info.to_csv(self.filePath, index=False, mode="a", header=False)

    def gettime(self, typename):
        # 读取csv文件
        data_info = pd.read_csv(self.filePath)
        index = self.find_exam(typename)
        if index != None:
            # 从 data_info 中提取出索引为 index 的行，第3列的值，并返回这个值
            return (data_info.iat[index, 2])

    def show_des(self, user_info):
        us, ps, timecount = self.show_exam()
        num = self.find_exam(user_info)
        # 删除一个科目后，这里会报错
        return ps[num], timecount[num]

    def define_exam(self, typename, des):  # 写入
        get_data = {"typename": typename, "description": des}
        df1 = pd.DataFrame(data=get_data)
        df1.to_csv(self.filePath, index=False, mode="a", header=False)

    def show_exam(self):  # 展示
        data_info = pd.read_csv(self.filePath)
        typename = data_info["手法名称"].tolist()
        typedes = data_info["手法描述"].tolist()
        examtime = data_info["考试时长"].tolist()
        return typename, typedes, examtime

    def find_exam(self, typename):  # 返回该灸法在type表中索引
        data_info = pd.read_csv(self.filePath)
        data = data_info["手法名称"].tolist()
        for i, j in enumerate(data):
            if typename == j:
                return i
        return None

    def refresh_exam(self, typename):  # 根据索引，删除行，然后初始化，重新写入！
        index = self.find_exam(typename)
        if index is not None:
            data_info = pd.read_csv(self.filePath)
            newData = data_info.drop(index)
            self.init_exam()

            df1 = pd.DataFrame(data=newData)
            df1.to_csv(self.filePath, index=False, mode="a", header=False)

            # # *************改（徐）删除admin中imgs和test_data中该科目的标准文件，其他用户不用管
            # if os.path.exists(os.path.join('test_data/admin', typename, '标准')):
            #     shutil.rmtree(os.path.join('test_data/admin', typename, '标准'))
            # if os.path.exists(os.path.join('imgs/admin', typename, '标准')):
            #     shutil.rmtree(os.path.join('imgs/admin', typename, '标准'))

        else:
            ShareInfo.logger.info("该科目不存在!")


# 创建轨迹表并存储轨迹数据
# 原：list1[maxArea1,maxArea2,...]
# 改：list1[(maxArea1,True),(maxArea2,Flase),...]
def create_csv_file(filepath, list_area_1, list_area_2):
    list1 = []
    list2 = []
    p1 = []
    p2 = []
    for maxArea1, p in list_area_1:
        list1.append(maxArea1)
        p1.append(not p)
    for maxArea2, p in list_area_2:
        list2.append(maxArea2)
        p2.append(not p)

    len1 = len(list1)
    len2 = len(list2)
    length = min(len1, len2)
    if len1 <= len2:
        t = p1
    else:
        t = p2
    x1 = []
    y1 = []
    x2 = []
    y2 = []
    d1 = []
    d2 = []
    valid_flag = []
    flag = 3
    for i in range(length):
        if flag % 3 == 0:
            flag = 1
            if length < 2:
                ShareInfo.logger.info("数据过短！")
            if i < length - 1:
                if list1[i] and list1[i + 1]:
                    x, y, w, h = list1[i][0], list1[i][1], list1[i][2], list1[i][3]
                    cx = x + w // 2
                    cy = y + h // 2
                    # if cx and cy:
                    x1.append(cx)
                    y1.append(cy)
                    f = 700
                    ##################################################3#
                    d = distance_to_camera(KNOWN_WIDTH, f, list1[i][2]) * 10
                    d1.append(d)
                else:
                    ShareInfo.logger.info("水平数据缺失！")
                    x1.append(x1[len(x1) - 1])
                    y1.append(y1[len(y1) - 1])
                    d1.append(d1[len(d1) - 1])

                if list2[i] and list2[i + 1]:
                    x, y, w, h = list2[i][0], list2[i][1], list2[i][2], list2[i][3]
                    cx = x + w // 2
                    cy = y + h // 2
                    # if cx and cy:
                    x2.append(cx)
                    y2.append(cy)
                    # KNOWN_WIDTH = 2.8
                    f = 714
                    d = distance_to_camera(KNOWN_WIDTH, f, list2[i][2]) * 10
                    d2.append(d)
                else:
                    ShareInfo.logger.info("垂直数据缺失！")
                    x2.append(x2[len(x2) - 1])
                    y2.append(y2[len(y2) - 1])
                    d2.append(d2[len(d2) - 1])

                if t[i] and t[i + 1]:
                    valid_flag.append(1)
                else:
                    valid_flag.append(0)
        else:
            flag += 1
    # 已经得到了x1,y1,x2,y2,d1,d2
    # 23/12/9 饶泽靖改动：在文件上新增四列，分别是x1,y1,y2的mm数值和运动速度mm/s
    # 速度的计算
    # 要用4个维度的其中一个维度来表示速度，其中，第3维度忽略，那么就要取3个维度中位移幅度最大的维度来表示，所以取3个list的最大最小值之差作比较
    range_x1 = max(x1) - min(x1)
    range_y1 = max(y1) - min(y1)
    range_y2 = max(y2) - min(y2)
    speed_list = []
    d = 200  # 灸条离摄像头的距离
    if range_x1 >= range_y1 and range_x1 > range_y2:
        speed_list = x1
        d = d1[0]
    elif range_y1 > range_x1 and range_y1 > range_y2:
        speed_list = y1
        d = d1[0]
    else:
        speed_list = y2
        d = d2[0]
    # 计算差值
    length2 = len(x1)
    speed_list2 = []
    speed_list2.append(0)
    for i in range(1, length2):
        speed_list2.append(abs(speed_list[i] - speed_list[i - 1]))

    convert_para = d / 801.54
    real_v = [round(x * convert_para * 4.35, 1) for x in speed_list2]  # 把像素单位转化为mm单位,4.35是一秒存4.35个点

    # 像素距离和实际距离的转换
    # 距离是根据实时检测艾条框的大小和焦距来计算的，艾条全部被框住，检测出的距离是最小的，也是最真实的
    real_d1 = min(d1)
    real_d2 = min(d2)
    focalLength = 801.54  # 焦距
    convert_para_d1 = real_d1 / focalLength
    convert_para_d2 = real_d2 / focalLength
    real_x1 = []
    real_x2 = []
    real_y1 = []
    real_y2 = []
    for i in range(length2):
        real_x1.append(round(x1[i] * convert_para_d1, 1))  # 转化成实际距离的x1
    for i in range(length2):
        real_y1.append(round(y1[i] * convert_para_d1, 1))  # 转化成实际距离的y1
    for i in range(length2):
        real_x2.append(round(x2[i] * convert_para_d2, 1))  # 转化成实际距离的x2
    for i in range(length2):
        real_y2.append(round(y2[i] * convert_para_d2, 1))  # 转化成实际距离的y2
    # 增加了valid_flag列，表示该点是否有效，为1表示非暂停时的数据，为0表示暂停时的数据
    area = {"x1": x1, 'y1': y1, 'x2': x2, 'y2': y2, 'd1': d1, 'd2': d2, "X(mm)": real_x1, "Y(mm)": real_y2,
            "Z(mm)": real_y1, "V(mm/s)": real_v, "valid_flag": valid_flag}  # 用列表a，b构造字典
    # 保存数据data格式，列表中嵌套元组，每个元组中表示每一行数据
    # 新增X,Y,Z,real_v四列。
    print(len(x1), len(real_x1), len(real_v),len(valid_flag))
    df1 = pd.DataFrame(data=area)
    df1.to_csv(filepath, index=False)


# 读取轨迹表数据
def read_csv_file(filepath):
    '''
    下面我们来读取数据拿到上面创建的csv文件，主要操作：
    - 读取每一行数据：一行代表一个样本
    - 读取每一列数据：一列表示所有样本的一个属性
    '''
    data_info = pd.read_csv(filepath).dropna()
    '''
    data_info 二维字符串列表(0,1,2,3) (4,5,6,7)
    x1,y1,w1,h1, x2,y2,w2,h2
    '''
    # 删除valid_flag为0的行
    data_info = data_info[data_info['valid_flag'] != 0]
    # 行数
    length = data_info.shape[0]
    # 获取指定列数据
    x1 = data_info['x1'].tolist()
    y1 = data_info['y1'].tolist()
    x2 = data_info['x2'].tolist()
    y2 = data_info['y2'].tolist()
    d1 = data_info['d1'].tolist()
    d2 = data_info['d2'].tolist()

    return length, x1, y1, x2, y2, d1, d2


# ？
def list_txt(path, list=None):
    if list != None:
        file = open(path, 'w')
        file.write(str(list))
        file.close()
        return None
    else:
        file = open(path, 'r')
        rdlist = eval(file.read())
        file.close()
        return rdlist


# 把列表索引0位置作为双端队列后端
class Deque:
    def __init__(self):
        self.items = []

    def isEmpty(self):  # 是否为空
        return self.items == []

    def addTail(self, item):  # 入队
        self.items.append(item)

    def addHead(self, item):  # 插入队头
        self.items.insert(0, item)

    def removeTail(self):  # 出队
        return self.items.pop()

    def removeHead(self):  # 弹出对头
        return self.items.pop(0)

    def size(self):
        return len(self.items)

    def getSum(self):
        sum = 0
        for i in range(self.size()):
            sum += self.items[i]
        return sum
