import numpy as np
from PyQt5.QtCore import QThread, pyqtSignal
import math
import pandas as pd
import scipy.optimize as optimize
from share import ShareInfo

float_formatter = lambda x: "%.2f" % x
np.set_printoptions(formatter={'float_kind': float_formatter})


class getScore(QThread):
    score = pyqtSignal(object)

    def __init__(self, file1, file2, cut_time, piece_time, tolerance, distinction, relyHeight):
        super(getScore, self).__init__()
        self.file1 = file1
        self.file2 = file2
        self.relyHeight = relyHeight  # 0:简单，1：中等，2：困难
        self.cut_time = cut_time
        self.piece_time = piece_time
        self.tolerance = tolerance / 100
        self.distinction = 7 - distinction
        self.score_list = []

    def target_func(self, x, a0, a1, a2, a3):
        # 返回一个sin公式 a0振幅,a1周期、频率，圆周运动角速度，a2相位，圆周运动起始位置即时间为0时点所在位置
        return a0 * np.sin(a1 * x + a2) + a3

    def linear_target_func(self, x, a0, a1):
        # 返回一个一次函数公式, y=a0*x+a1
        return a0 * x + a1

    def getArguments(self, s):
        x = np.arange(0, len(s))
        fs = np.fft.fftfreq(len(x), x[1] - x[0])  # 傅里叶变换fft得到一个初值，fftfreq返回傅里叶变换的采样频率,自动生成一个频率范围
        Y = abs(np.fft.fft(s))  # fft计算一维傅里叶变换,abs函数主要作用就是计算数字的绝对值
        freq = abs(fs[np.argmax(Y[1:]) + 1])  # np.argmax用于返回一个numpy数组中最大值的索引值
        a0 = max(s) - min(s)  # max() 方法返回给定参数的最大值，参数可以为序列
        a1 = 2 * np.pi * freq
        a2 = 0
        a3 = np.mean(s)  # 求均值
        p0 = [a0, a1, a2, a3]

        para, _ = optimize.curve_fit(self.target_func, x, s, p0=p0,
                                     maxfev=500000)  # 三角函数拟合 p0参数的初始猜测（长度 N），如果为None，则初始值为1

        return para[0], para[1], para[2], para[3]

    def discrete_scale(self, data, num):
        import numpy as np
        import copy
        """
        :param data: 原始一维矩阵数据
        :param num: 设定的样本长度
        :return d1: 目标矩阵输出
        """
        lens = data.shape[0]  # 原始数据长度
        if lens < num:  # 样本扩展
            t = (lens - 1) / (num - 1)  # 映射差值
            d0 = np.array(range(num))  # 序列映射
            d0 = d0 * t

            d0_1 = copy.deepcopy(d0).astype(int)  # 整数部分
            d0_0 = d0 - d0_1  # 小数部分
            dist = data[1:] - data[:-1]  # 维度减小一个数据
            d1_1 = data[d0_1]
            d1_0 = dist[d0_1[:-1]]
            d1_0 = d1_0 * d0_0[:-1]
            d1 = copy.deepcopy(d1_1[:-1] + d1_0)
            d1 = np.hstack((d1, data[-1]))

        elif lens > num:  # 样本压缩
            t = (lens - 1) / num  # 映射差值 分成7个给值区域
            d0 = np.array(range(num + 1))  # 序列映射
            d0 = d0 * t

            d0_1 = copy.deepcopy(d0).astype(int)  # 整数部分
            list = []
            for i in range(d0_1.shape[0] - 1):
                list.append(np.mean(data[d0_1[i]:d0_1[i + 1] + 1]))
            d1 = np.array(list)

        else:  # 目标长度与原始长度相同
            d1 = data
        return d1

    def distanceCalculate(self, s1, s2):
        # a代表s1序列的参数，b代表s2序列的参数
        a0, a1, a2, a3 = self.getArguments(s1)
        b0, b1, b2, b3 = self.getArguments(s2)
        s1_len = s1.__len__()
        s2_len = s2.__len__()
        min_dist = 1e6

        if abs(a0) < 10 or round(np.pi / a1) > s1_len or abs(b0) < 10 or round(
                np.pi / b1) > s2_len:  # 如果标准轨迹拟合出的振幅小于10，则不符合sin型，用线性回归方法重新拟合参数
            A0 = a0
            B0 = b0
            A1 = a1
            B1 = b1
            x1 = np.arange(0, len(s1))
            x2 = np.arange(0, len(s2))
            a0 = 0
            a1 = 580
            p0 = [a0, a1]
            para_s1, _ = optimize.curve_fit(self.linear_target_func, x1, s1, p0=p0)  # 线性拟合 p0参数的初始猜测（长度 N）,斜率0，上移580
            para_s2, _ = optimize.curve_fit(self.linear_target_func, x2, s2, p0=p0)  # 线性拟合 p0参数的初始猜测（长度 N）,斜率0，上移580
            # a0 = para_s1[0]
            a1 = para_s1[1]
            # b0 = para_s2[0]
            b1 = para_s2[1]
            overlap_uper = min(s1.__len__(), s2.__len__())  # 重叠上限
            ShareInfo.logger.info('重叠上限：{}'.format(s1.__len__(), s2.__len__()))
            calculate_len = ((s1.__len__() + overlap_uper) / 2)  # 计算长度
            ShareInfo.logger.info('长度：{}'.format(calculate_len))
            for v_move_iteration in range(-40, 40, 2):
                dist = math.sqrt(sum((s1[0:overlap_uper] - s2[0:overlap_uper] - a1 + b1 + v_move_iteration) ** 2))
                min_dist = min(min_dist, dist)
            if abs(A0) < 10 or round(np.pi / A1) > s1_len:
                if abs(B0) > 30:
                    min_dist = min_dist * 3
            if abs(B0) < 10 or round(np.pi / B1) > s2_len:
                if abs(A0) > 30:
                    min_dist = min_dist * 3
            return min_dist, calculate_len

        else:  # 如果拟合的形状是sin型，就仍然按照拉伸平移的方法计算距离
            T = 2 * np.pi / a1  # 周期
            h_scale = abs(round(len(s2) * b1 / a1))  # 水平拉伸系数
            v_scale = abs(a0 / b0)  # 垂直拉伸系数

            h_move0 = a2 / a1 - b2 / a1
            if h_move0 > 0:
                h_move = round(T - h_move0)
            else:
                h_move = round(-h_move0)  # 水平平移系数
            s2_h_scaled = self.discrete_scale(s2, h_scale)  # 水平拉伸
            s2_vmove_scaled = s2_h_scaled + ((abs(a3 / a0) - abs(b3 / b0)) * abs(b0))
            s2_hv_scaled = s2_vmove_scaled * v_scale
            calculate_len = 0
            if h_move > 50: h_move = 10
            for v_move in range(-200, 200, 10):
                for h_move_iteration in range(h_move - 100, h_move + 100, 2):
                    if h_move_iteration < 0: h_move_iteration = 0
                    overlap_uper = min(s1.__len__(), s2_hv_scaled.__len__() + h_move_iteration)  # 重叠上限
                    if overlap_uper - h_move_iteration > 50 or overlap_uper - h_move_iteration == s2_hv_scaled.__len__():

                        dist = math.sqrt(
                            sum((s1[h_move_iteration:overlap_uper] - s2_hv_scaled[
                                                                     0:overlap_uper - h_move_iteration] + v_move) ** 2))

                        if dist < min_dist:
                            min_dist = dist
                            calculate_len = ((s1.__len__() + overlap_uper) / 2)
                        else:
                            pass
            for i in range(1, 5):
                for j in range(1, s2_hv_scaled.__len__() - 1):
                    s2_hv_scaled[j] = s2_hv_scaled[j - 1] * (i / 5) + s2_hv_scaled[j + 1] * ((5 - i) / 5)  # 调整采样点
                if h_move > 50: h_move = 10
                for v_move in range(-200, 200, 10):
                    for h_move_iteration in range(h_move - 100, h_move + 100, 2):
                        if h_move_iteration < 0: h_move_iteration = 0
                        overlap_uper = min(s1.__len__(), s2_hv_scaled.__len__() + h_move_iteration)  # 重叠上限
                        if overlap_uper - h_move_iteration > 50 or overlap_uper - h_move_iteration == s2_hv_scaled.__len__():

                            dist = math.sqrt(
                                sum((s1[h_move_iteration:overlap_uper] - s2_hv_scaled[
                                                                         0:overlap_uper - h_move_iteration] + v_move) ** 2))
                            if dist < min_dist:
                                min_dist = dist
                                calculate_len = ((s1.__len__() + overlap_uper) / 2)
                            else:
                                pass

            return min_dist, calculate_len

    def sumDistancecalculate(self, s1, s2):
        sumDistance = 0  # 每一段加起来的距离总和
        calculate_len_sum = 0  # 每一段的距离分母
        s2_len = s2.__len__()
        # piece_time传进来的分钟数
        piece_length = self.piece_time * 387
        piece_num = int(s2_len / piece_length)  # 900大概为3分钟采样的点数
        if piece_num == 0:  # 采样少于3分钟，直接算
            distance_piece, calculate_len = self.distanceCalculate(s1, s2)
            sumDistance = sumDistance + distance_piece  # 分段距离加起来
            calculate_len_sum = calculate_len_sum + calculate_len  # 计算长度加起来
            return sumDistance / calculate_len_sum

        for i in range(1, piece_num + 1):
            if i == piece_num:  # 最后的分段
                s1_piece = s1[((i - 1) * piece_length):]
                s2_piece = s2[((i - 1) * piece_length):]
                # 计算分段距离，函数返回分段距离 和 计算的长度
                distance_piece, calculate_len = self.distanceCalculate(s1_piece, s2_piece)
                sumDistance = sumDistance + distance_piece  # 分段距离加起来
                calculate_len_sum = calculate_len_sum + calculate_len  # 计算长度加起来
            else:
                s1_piece = s1[((i - 1) * piece_length):(i * piece_length)]
                s2_piece = s2[((i - 1) * piece_length):(i * piece_length)]
                # 计算分段距离，函数返回分段距离 和 计算的长度
                distance_piece, calculate_len = self.distanceCalculate(s1_piece, s2_piece)
                sumDistance = sumDistance + distance_piece  # 分段距离加起来
                calculate_len_sum = calculate_len_sum + calculate_len  # 计算长度加起来

        return sumDistance / calculate_len_sum

    def logN(self, base, x):
        return np.log(x) / np.log(base)

    def getScore(self):
        self.score_list.clear()
        s1 = pd.read_csv(self.file1).dropna()
        print(s1.columns)
        # 删除d1,d2列,实验不需要
        s1_np = np.array(s1.drop(columns=['d1', 'd2', 'X(mm)', 'Y(mm)', 'Z(mm)', 'V(mm/s)']))
        valid_flag1=4
        s1_np = s1_np[s1_np[:,valid_flag1] != 0]
        s2 = pd.read_csv(self.file2).dropna()
        # 删除d1,d2列,实验不需要
        s2_np = np.array(s2.drop(columns=['d1', 'd2', 'X(mm)', 'Y(mm)', 'Z(mm)', 'V(mm/s)']))
        s2_np = s2_np[s2_np[:, valid_flag1] != 0]
        length = s1_np.__len__()
        length2 = s2_np.__len__()

        cut_length = self.cut_time * 6
        if cut_length >= length2:
            cut_length = length2 - 10

        x1 = np.array(s1_np)[:, 0][cut_length:]
        y1 = np.array(s1_np)[:, 1][cut_length:]
        x2 = np.array(s1_np)[:, 2][cut_length:]
        y2 = np.array(s1_np)[:, 3][cut_length:]
        x3 = np.array(s2_np)[:, 0][cut_length:]
        y3 = np.array(s2_np)[:, 1][cut_length:]
        x4 = np.array(s2_np)[:, 2][cut_length:]
        y4 = np.array(s2_np)[:, 3][cut_length:]
        self.max_len = length

        if abs(length - length2) > 200:
            self.score.emit(0)
        else:

            # 更新距离
            # 0维距离误差
            self.dis11 = round(self.sumDistancecalculate(x1, x3), 2)
            self.traceRange1 = (x1.max() - x1.min()) / 2
            self.score_list.append(self.dis11)
            # 1维距离误差
            self.dis12 = round(self.sumDistancecalculate(y1, y3), 2)
            self.traceRange2 = (y1.max() - y1.min()) / 2
            self.score_list.append(self.dis12)
            # 2维距离误差
            self.dis13 = round(self.sumDistancecalculate(x2, x4), 2)
            self.traceRange3 = (x2.max() - x2.min()) / 2
            self.score_list.append(self.dis13)
            # 3维距离误差
            self.dis14 = round(self.sumDistancecalculate(y2, y4), 2)
            self.traceRange4 = (y2.max() - y2.min()) / 2
            self.score_list.append(self.dis14)
            # 总距离误差
            self.total_dist = np.round(self.dis11 + self.dis12 + self.dis14, 4)
            self.total_traceRange = max(self.traceRange1, self.traceRange2, self.traceRange2, self.traceRange4)
            self.total_convertDist = round(max(self.total_dist - self.total_traceRange * self.tolerance, 0.01), 2)
            ShareInfo.logger.info('总距离误差最大值：{}'.format(self.total_traceRange))
            self.score_list.append(self.total_dist)

            # if self.relyHeight == 0:
            #     t = self.logN(self.distinction * 3, (self.total_convertDist / 2 + 1))
            #     self.score_num = 100 * 3 / (3 + t)
            #     self.score_num = round(self.score_num, 2)
            #     self.score_list.append(self.score_num)
            #     self.score.emit(self.score_list)
            # elif self.relyHeight == 1:
            #     t = self.logN(self.distinction * 2, (self.total_convertDist / 2 + 1))
            #     self.score_num = 100 * 3 / (3 + t)
            #     self.score_num = round(self.score_num, 2)
            #     self.score_list.append(self.score_num)
            #     self.score.emit(self.score_list)
            # elif self.relyHeight == 2:
            #     t = self.logN(self.distinction, (self.total_convertDist / 2 + 1))
            #     self.score_num = 100 * 3 / (3 + t)
            #     self.score_num = round(self.score_num, 2)
            #     self.score_list.append(self.score_num)
            #     self.score.emit(self.score_list)
            # 改为直接为难度指数
            # 防止小于1变为负数
            d = 1 + self.distinction / self.relyHeight * 15
            t = self.logN(d, (self.total_convertDist / 2 + 1))
            self.score_num = 100 * 3 / (3 + t)
            self.score_num = round(self.score_num, 2)
            self.score_list.append(self.score_num)
            self.score.emit(self.score_list)

    def run(self):
        self.getScore()
