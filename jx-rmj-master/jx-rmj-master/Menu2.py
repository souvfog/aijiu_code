import cv2
import time
from PIL import Image, ImageDraw, ImageFont

import numpy as np
from PyQt5 import QtGui
from PyQt5.QtCore import QThread, pyqtSignal, QMutex
from PyQt5.QtWidgets import QFileDialog
from Trace_Record import distance_to_camera
from color_match import match1, match2, matchTrain1, matchTrain2
from save_data import Deque
from share import ShareInfo

qmut_1 = QMutex()

# 默认参数
# m_num_l 是最小数据量，m_err_l 是错误次数阈值，m_max_l 是默认扩散长度
m_num_l = 3
m_err_l = 5
m_max_l = 100

# 绘制暂停图标
def draw_paused_overlay(image):
    # 获取图像的尺寸
    height, width, _ = image.shape

    # 设置暂停符号的大小
    pause_width = 50
    pause_height = 150

    # 计算两个暂停符号的中心位置
    center_x = width // 2
    center_y = height // 2

    # 计算第一个矩形的左上角和右下角坐标
    rect1_start = (center_x - pause_width - 10, center_y - pause_height // 2)
    rect1_end = (center_x - 10, center_y + pause_height // 2)

    # 计算第二个矩形的左上角和右下角坐标
    rect2_start = (center_x + 10, center_y - pause_height // 2)
    rect2_end = (center_x + pause_width + 10, center_y + pause_height // 2)

    # 在图像上绘制暂停符号（两个矩形）
    cv2.rectangle(image, rect1_start, rect1_end, (0, 0, 255), -1)  # 红色矩形
    cv2.rectangle(image, rect2_start, rect2_end, (0, 0, 255), -1)  # 红色矩形

    return image


def add_text(image, text="空格：暂停/开始", font_size=40, color=(255, 255, 255), bg_color=(0, 0, 0), margin=10):
    """
    在OpenCV图像的右下角添加文字。

    参数:
        image: OpenCV图像(numpy数组)
        text: 要显示的文字(默认: "暂停")
        font_scale: 字体大小(默认: 1)
        thickness: 文字粗细(默认: 2)
        color: 文字颜色，BGR格式(默认: 白色)
        bg_color: 文字背景色(默认: 黑色)
        margin: 边缘留白像素数(默认: 10像素)

    返回:
        image: 添加了文字的图像
    """

    # OpenCV图像从BGR转为RGB
    img_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(img_rgb)
    # 创建绘图对象
    draw = ImageDraw.Draw(pil_img)

    # 加载字体，需要指定系统中存在的中文字体
    try:
        # Windows系统
        font = ImageFont.truetype("simhei.ttf", font_size)  # 黑体
    except IOError:
        try:
            # macOS系统
            font = ImageFont.truetype("PingFang.ttc", font_size)
        except IOError:
            try:
                # Linux系统
                font = ImageFont.truetype("DejaVuSans.ttf", font_size)
            except IOError:
                # 如果找不到任何字体，使用默认字体
                font = ImageFont.load_default()

    # 计算文本大小
    try:
        # 较新版PIL中的方法
        text_bbox = draw.textbbox((0, 0), text, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        text_height = text_bbox[3] - text_bbox[1]
    except AttributeError:
        # 兼容旧版PIL
        text_width, text_height = draw.textsize(text, font=font)

    # 获取图像尺寸
    width, height = pil_img.size

    # 计算文字位置(右下角)
    text_x = width - text_width - margin
    text_y = height - text_height - margin

    # 添加背景矩形
    draw.rectangle(
        [(text_x - 5, text_y - 5), (text_x + text_width + 5, text_y + text_height + 5)],
        fill=bg_color
    )

    # 添加文字
    draw.text((text_x, text_y), text, font=font, fill=color)
    result = np.array(pil_img)

    return result

# 绘制倒计时函数
def draw_countdown_overlay(image, remaining):
    # 获取图像的尺寸
    height, width, _ = image.shape

    # 设置字体和字号
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 3
    font_thickness = 4

    # 计算文本的大小
    text = str(remaining)
    (text_width, text_height), _ = cv2.getTextSize(text, font, font_scale, font_thickness)

    # 计算文本的位置
    text_x = int((width - text_width) / 2)
    text_y = int((height + text_height) / 2)

    # 在图像上绘制文本
    image = cv2.putText(image, text, (text_x, text_y), font, font_scale, (0, 255, 0), font_thickness)
    return image

class WebcamStream1(QThread):
    getArea1 = pyqtSignal(object)
    getInfo1 = pyqtSignal(str)

    def __init__(self, ui, camera_label, cam_num, parent=None):
        super(WebcamStream1, self).__init__(parent)
        self.ui = ui
        self.camera_label = camera_label
        self.cam_num = cam_num
        self.btn_save_flag = 0#是否保存视频

        self.color_pick = 0#颜色选择
        self.stopped = False
        self.center = [0, 0]
        # self.trace_path = []
        # self.dtw_list1 = Deque()

        self.start_time = cv2.getTickCount()
        # 测算距离
        try:
            # 尝试打开指定编号的摄像头，并使用DirectShow作为视频捕获后端
            self.cap = cv2.VideoCapture(self.cam_num, 0 + cv2.CAP_DSHOW)
        except Exception as e:
            ShareInfo.logger.info('摄像头1画面获取失败(视频线程类)')
            ShareInfo.logger.error(e)

        # **********徐
        self.pre_center = self.center
        self.pre_area = [0, 0, 1, 1]
        self.working = True  # 是否终止这个摄像头
        self.video_writer = None

        # 贺·为了解决偏移引入的4个变量
        # 判断上一帧是否有效
        self.pre_isTrue = False
        # 用于计算识别长度的跟踪变量
        # 'sum_l' 是总长度和，'num_l' 是计数，'err_l' 是错误次数
        # 平均长度通过 sum_l / num_l 计算
        # 如果错误次数超过阈值，则重新计算
        self.sum_l = 0
        self.num_l = 0
        self.err_l = 0

        # 贺、添加是否暂停的两个变量
        self.paused = False  # 控制视频采集暂停
        self.is_collecting = False  # 控制是否在采集阶段，只有在采集阶段才监听空格
        # 记录暂停总时长
        self.total_pause_time = 0  # 总暂停时长（单位：秒）
        self.pause_start_time = 0  # 暂停开始时间
        # ----------------- 新增倒计时相关变量 -----------------
        # 用于结束暂停时的倒计时
        self.countdown_active = False  # 是否处于倒计时状态（结束暂停后启动倒计时）
        self.countdown_time = 3        # 倒计时时长3秒
        self.countdown_start = 0       # 倒计时开始的时间戳
        # -------------------------------------------------------

    def run(self):
        str1 = "成功打开摄像头"
        self.getInfo1.emit(str1)  # 送状态信息给连接的槽函数

        if self.cap.isOpened() is False:
            self.getInfo1.emit("请检测相机与电脑是否连接正确!")

        # 读取帧速率fps
        else:
            self.cap.set(cv2.CAP_PROP_FPS, 30)  # 设置视频帧率
            fps_input_stream = int(self.cap.get(cv2.CAP_PROP_FPS))  # 获取视频帧率

            str1 = "视频帧速率: {}".format(fps_input_stream)
            # emit()函数用于发射信号，参数是信号携带的数据
            self.getInfo1.emit(str1)
            # 在OpenCV中，cv2.VideoCapture.set(propId, value) 方法用于设置视频捕获对象的属性
            self.cap.set(3, 1280)  # 将视频的宽度设置为 1280 像素
            self.cap.set(4, 720)  # 将视频的高度设置为 720 像素
            # 获取画面尺寸
            frame_height = self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
            frame_width = self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)

            str1 = f"视频宽：{frame_width}和视频高：{frame_height}"
            self.getInfo1.emit(str1)

            while self.working:#working代表摄像头是否在运行
                # cv2.VideoCapture.read()方法返回两个值，第一个是布尔值，表示是否成功读取帧，第二个是帧本身
                # flag为True表示读取成功，frame为读取到的帧（三维矩阵，形状通常是【高度，宽度，通道数】）
                flag, frame = self.cap.read()  # video.read()是按帧读取视频,读取正确flag即为True；frame是每一帧的图像，是一个三维矩阵
                if flag is False:
                    self.getInfo1.emit("未能读取到新的视频帧!")
                    self.stopped = True
                    self.cap = cv2.VideoCapture(self.cam_num, 0 + cv2.CAP_DSHOW)
                    self.cap.set(3, 1280)
                    self.cap.set(4, 720)
                else:
                    # 画面中间的小红点
                    cv2.circle(frame, (640, 360), 3, (0, 0, 255), thickness=4)
                    # 是否颜色识别,即是否选择了艾条颜色
                    if self.color_pick:
                        from window import color_limit1
                        area = ()
                        # 画面 艾灸条中心位置 矩形区域(颜色识别出的)
                        # 处理后的帧上会有一个标记出的区域，这个区域表示匹配到的目标物体的位置
                        # 如果num_l小于m_num_l，这一最小数据量，说明还没有达到使用计算平均长度的条件，直接使用默认扩散长度
                        if self.num_l < m_num_l:#返回值是frame, centerP, maxArea(x,y,w,h), isTrue
                            show1, self.center, area, isTrue = match1(frame, self.center, area, self.pre_center,
                                                                      self.pre_area, self.pre_isTrue, m_max_l)
                        else: # 如果num_l大于m_num_l，说明已经达到使用计算平均长度的条件
                            show1, self.center, area, isTrue = match1(frame, self.center, area, self.pre_center,
                                                                      self.pre_area, self.pre_isTrue,
                                                                      self.sum_l / self.num_l)

                        # 更新前一帧的属性
                        self.pre_center = self.center
                        self.pre_area = area
                        self.pre_isTrue = isTrue
                        # 如果检测到区域，计算更新扩散长度
                        if len(area) >= 4:
                            # 计算矩形区域的对角线长度的一半
                            mlen = np.sqrt((area[2] / 2) ** 2 + (area[3] / 2) ** 2)
                            # 如果num_l小于m_num_l，这一最小数据量，直接加上这个长度，计数加1
                            if self.num_l < m_num_l:
                                self.sum_l += mlen
                                self.num_l += 1
                            # 如果num_l大于m_num_l，判断是不是突变量，如果是就排除且错误次数加1，不是就加上这个长度，计数加1
                            else:
                                if self.sum_l / self.num_l + 20 > mlen > self.sum_l / self.num_l - 20:
                                    self.sum_l = self.sum_l + mlen
                                    self.num_l += 1
                                    self.err_l = 0
                                else:
                                    self.err_l += 1
                                # 如果连续5次检测到的长度，说明问题可能靠近或远离，重新计算
                                if self.err_l > m_err_l:
                                    self.sum_l = 0
                                    self.num_l = 0
                                    self.err_l = 0
                        # 矩形框中心位置，即轨迹mn
                        # self.trace_path.append(self.center)
                        # 在存放之前先处理画面
                        if self.paused:
                            if not self.countdown_active:
                                show1 = draw_paused_overlay(show1)
                            else:
                                elapsed = cv2.getTickCount() - self.countdown_start
                                remaining = self.countdown_time - int(elapsed / cv2.getTickFrequency())
                                if remaining > 0:
                                    show1 = draw_countdown_overlay(show1, remaining)
                                else:
                                    self.countdown_active = False
                                    self.paused = False
                                    # 更新总暂停时间
                                    pt = (cv2.getTickCount() - self.pause_start_time) / cv2.getTickFrequency()
                                    self.total_pause_time += pt
                                    self.getInfo1.emit(f"本次暂停{round(pt,2)}s,录制继续")

                        # 存视频和轨迹
                        if self.btn_save_flag == 1:
                            # 存画面（存本地视频，一帧一帧的存）
                            self.video_writer.write(show1)
                            self.getArea1.emit((area,self.paused))  # 发送图像帧给连接的槽函数，记录摄像头收集到的区域的轨迹area
                        # if area:
                        #     w = area[2]
                        #     KNOWN_WIDTH = 2.5
                        #     f = 714
                        #     # 艾灸条离摄像头的距离
                        #     dist = distance_to_camera(KNOWN_WIDTH, f, w)
                        #     if self.dtw_list1.size() < 10:
                        #         self.dtw_list1.addTail(round(dist))
                        #
                        #     else:
                        #         self.dtw_list1.removeHead()
                        #         self.dtw_list1.removeHead()
                        #         self.dtw_list1.removeHead()
                        #         self.dtw_list1.removeHead()
                        #         self.dtw_list1.removeHead()

                        now_time = cv2.getTickCount()
                        count = (now_time - self.start_time) / cv2.getTickFrequency()
                        count = round(count, 2)
                        cv2.putText(show1, r"time:" + str(count), (300, 60), cv2.FONT_HERSHEY_PLAIN, 4, (0, 0, 255), 3)
                        show1 = add_text(show1, "空格：暂停/开始")
                        # show1 = cv2.cvtColor(show1, cv2.COLOR_BGR2RGB)
                        showImage1 = QtGui.QImage(show1.data, show1.shape[1], show1.shape[0],
                                                  QtGui.QImage.Format_RGB888)

                        self.camera_label.setPixmap(QtGui.QPixmap.fromImage(showImage1))
                        self.camera_label.setScaledContents(True)

                        # time.sleep(0.01)
                    else:
                        show1 = add_text(frame, "空格：暂停/开始")
                        # show1 = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                        showImage1 = QtGui.QImage(show1.data, show1.shape[1], show1.shape[0],
                                                  QtGui.QImage.Format_RGB888)

                        self.camera_label.setPixmap(QtGui.QPixmap.fromImage(showImage1))
                        self.camera_label.setScaledContents(True)

    def toggle_pause(self):
        """
        切换暂停/继续状态，只在采集状态下生效
        """
        if self.is_collecting:
            if not self.paused:
                self.paused = True
                self.pause_start_time = cv2.getTickCount()  # 记录暂停开始的时间
                self.getInfo1.emit("录制暂停")
            elif self.countdown_active:
                pass
            else:
                self.countdown_active = True
                self.countdown_start = cv2.getTickCount()  # 使用高精度计时器启动倒计时


    # 距离计算函数，计算物体到摄像头的距离
    def distance_to_camera(self, knownWidth, focalLength, perWidth):
        return (knownWidth * focalLength) / perWidth

    def stop(self):
        self.working = False

    # 视频线程类再次使用时需要将成员变量初始化，同创建对象时是一样的意思
    def init_again(self, camera_label, cam_num):
        self.camera_label = camera_label
        self.cam_num = cam_num
        self.btn_save_flag = 0

        self.color_pick = 0
        self.stopped = False
        self.center = [0, 0]
        # self.trace_path = []
        # self.dtw_list1 = Deque()

        self.start_time = cv2.getTickCount()
        # 测算距离
        try:
            self.cap = cv2.VideoCapture(self.cam_num, 0 + cv2.CAP_DSHOW)
        except Exception as e:
            ShareInfo.logger.info('摄像头1画面获取失败(视频线程类)')
            ShareInfo.logger.error(e)

        # **********徐
        self.pre_center = self.center
        self.pre_area = [0, 0, 1, 1]
        self.working = True  # 是否终止这个摄像头
        self.video_writer = None

        # 贺·重置变量
        self.pre_isTrue = False

        self.sum_l = 0
        self.num_l = 0
        self.err_l = 0

        # 贺、添加是否暂停的两个变量
        self.paused = False  # 控制视频采集暂停
        self.is_collecting = False  # 控制是否在采集阶段，只有在采集阶段才监听空格
        self.total_pause_time = 0  # 总暂停时长（单位：秒）
        self.pause_start_time = 0  # 暂停开始时间
        # 用于结束暂停时的倒计时
        self.countdown_active = False  # 是否处于倒计时状态（结束暂停后启动倒计时）
        self.countdown_time = 3        # 倒计时时长3秒
        self.countdown_start = 0       # 倒计时开始的时间戳

class WebcamStream2(QThread):
    getArea2 = pyqtSignal(object)
    getInfo2 = pyqtSignal(str)
    timeCount = pyqtSignal(str)

    def __init__(self, ui, camera_label, cam_num, parent=None):
        super(WebcamStream2, self).__init__(parent)
        self.ui = ui
        self.camera_label = camera_label
        self.cam_num = cam_num
        self.btn_save_flag = 0
        self.color_pick = 0
        self.begin_exam = 0

        self.cnt = 0  # 用于判断考试开始 10帧

        self.stopped = False
        self.center = [0, 0]
        # self.trace_path = []
        self.dtw_list2 = Deque()

        self.start_time = cv2.getTickCount()
        try:
            self.cap = cv2.VideoCapture(self.cam_num, 0 + cv2.CAP_DSHOW)
        except Exception as e:
            ShareInfo.logger.info('摄像头2画面获取失败(视频线程类)')
            ShareInfo.logger.error(e)

        # **********徐
        self.pre_center = self.center  # 画面中没有颜色区域时用
        self.pre_area = [0, 0, 1, 1]
        self.working = True
        self.video_writer = None

        # 贺·为了解决偏移引入的4个变量
        self.pre_isTrue = False

        self.sum_l = 0
        self.num_l = 0
        self.err_l = 0

        # 贺、添加是否暂停的两个变量
        self.paused = False  # 控制视频采集暂停
        self.is_collecting = False  # 控制是否在采集阶段，只有在采集阶段才监听空格
        self.countdown_active = False  # 是否处于倒计时状态（结束暂停后启动倒计时）
        # 记录暂停总时长
        self.total_pause_time = 0  # 总暂停时长（单位：秒）
        self.pause_start_time = 0  # 暂停开始时间
        self.countdown_time = 3        # 倒计时时长3秒
        self.countdown_start = 0       # 倒计时开始的时间戳
    def run(self):
        if self.cap.isOpened() is False:
            str1 = "获取相机失败！"
            self.getInfo2.emit(str1)

        # 读取帧速率fps
        else:
            self.cap.set(cv2.CAP_PROP_FPS, 30)
            fps_input_stream = int(self.cap.get(cv2.CAP_PROP_FPS))
            str1 = "视频帧速率: {}".format(fps_input_stream)
            self.getInfo2.emit(str1)
            self.cap.set(3, 1280)
            self.cap.set(4, 720)
            frame_height = self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
            frame_width = self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)
            str1 = f"视频宽：{frame_width}和视频高：{frame_height}"
            self.getInfo2.emit(str1)

            while self.working:
                flag, frame = self.cap.read()

                if flag is False:
                    self.getInfo2.emit("未能获取到新的视频帧")

                    self.stopped = True
                    self.cap = cv2.VideoCapture(self.cam_num, 0 + cv2.CAP_DSHOW)
                    self.cap.set(3, 1280)
                    self.cap.set(4, 720)

                else:
                    # cv2.rectangle(frame, (320, 180), (960, 540), (255, 255, 0), 1)
                    cv2.circle(frame, (640, 360), 3, (0, 0, 255), thickness=4)
                    if self.color_pick:
                        area = ()
                        if self.num_l < m_num_l:
                            show1, self.center, area, isTrue = match2(frame, self.center, area, self.pre_center,
                                                                      self.pre_area, self.pre_isTrue, m_num_l)
                        else:
                            show1, self.center, area, isTrue = match2(frame, self.center, area, self.pre_center,
                                                                      self.pre_area, self.pre_isTrue,
                                                                      self.sum_l / self.num_l)
                        self.pre_center = self.center
                        self.pre_area = area
                        self.pre_isTrue = isTrue

                        if len(area) >= 4:
                            mlen = np.sqrt((area[2] / 2) ** 2 + (area[3] / 2) ** 2)
                            if self.num_l < m_num_l:
                                self.sum_l += mlen
                                self.num_l += 1
                            else:
                                if self.sum_l / self.num_l + 20 > mlen > self.sum_l / self.num_l - 20:
                                    self.sum_l = self.sum_l + mlen
                                    self.num_l += 1
                                    self.err_l = 0
                                else:
                                    self.err_l += 1
                                if self.err_l > m_err_l:
                                    self.sum_l = 0
                                    self.num_l = 0
                                    self.err_l = 0

                        # self.trace_path.append(self.center)
                        # 在存放之前先处理画面
                        if self.paused:
                            if not self.countdown_active:
                                show1 = draw_paused_overlay(show1)
                            else:
                                elapsed = cv2.getTickCount() - self.countdown_start
                                remaining = self.countdown_time - int(elapsed / cv2.getTickFrequency())
                                if remaining > 0:
                                    show1 = draw_countdown_overlay(show1, remaining)
                                else:
                                    self.countdown_active = False
                                    self.paused = False
                                    # 更新总暂停时间
                                    pt = (cv2.getTickCount() - self.pause_start_time) / cv2.getTickFrequency()
                                    self.total_pause_time += pt
                                    self.getInfo2.emit(f"本次暂停{round(pt,2)}s,录制继续")
                        # 存视频和轨迹
                        if self.btn_save_flag == 1:
                            self.video_writer.write(show1)
                            self.getArea2.emit((area,self.paused))

                        if area:
                            w = area[2]
                            KNOWN_WIDTH = 2.2
                            f = 714
                            dist = distance_to_camera(KNOWN_WIDTH, f, w)
                            if self.dtw_list2.size() < 10:
                                self.dtw_list2.addTail(round(dist))

                            else:
                                self.cnt += 1
                                self.dtw_list2.removeHead()
                                self.dtw_list2.removeHead()
                                self.dtw_list2.removeHead()
                                self.dtw_list2.removeHead()
                                self.dtw_list2.removeHead()

                                if self.begin_exam == 1:
                                    if self.cnt == 10:
                                        # 这是在科目录入中显示 开始考试 的源头
                                        # 不过这会造成另一个错误，麻了
                                        self.begin_exam = 0
                                        self.getInfo2.emit("开始考试！")
                                else:
                                    self.cnt = 0
                        now_time = cv2.getTickCount()
                        count = (now_time - self.start_time) / cv2.getTickFrequency()
                        count = round(count, 2)
                        if not self.paused:
                            self.timeCount.emit(str(count-round(self.total_pause_time, 2)))
                        cv2.putText(show1, r"time:" + str(count), (300, 60), cv2.FONT_HERSHEY_PLAIN, 4, (0, 0, 255), 3)
                        show1 = add_text(frame, "空格：暂停/开始")
                        # show1 = cv2.cvtColor(show1, cv2.COLOR_BGR2RGB)
                        showImage1 = QtGui.QImage(show1.data, show1.shape[1], show1.shape[0],
                                                  QtGui.QImage.Format_RGB888)

                        self.camera_label.setPixmap(QtGui.QPixmap.fromImage(showImage1))
                        self.camera_label.setScaledContents(True)
                        # 可能造成2-3秒的时间暂停
                        # time.sleep(0.01)
                    else:
                        show1 = add_text(frame, "空格：暂停/开始")
                        # show1 = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                        showImage1 = QtGui.QImage(show1.data, show1.shape[1], show1.shape[0],
                                                  QtGui.QImage.Format_RGB888)

                        self.camera_label.setPixmap(QtGui.QPixmap.fromImage(showImage1))
                        self.camera_label.setScaledContents(True)

    # 距离计算函数
    def distance_to_camera(self, knownWidth, focalLength, perWidth):
        return (knownWidth * focalLength) / perWidth

    def stop(self):
        self.working = False

    def toggle_pause(self):
        """
        切换暂停/继续状态，只在采集状态下生效
        """
        if self.is_collecting:
            if not self.paused:
                self.paused = True
                self.pause_start_time = cv2.getTickCount()
                self.getInfo2.emit("录制暂停")
            elif self.countdown_active:
                pass
            else:
                self.countdown_active = True
                self.countdown_start = cv2.getTickCount()  # 使用高精度计时器启动倒计时

    def init_again(self, camera_label, cam_num):
        self.camera_label = camera_label
        self.cam_num = cam_num
        self.btn_save_flag = 0
        self.color_pick = 0
        self.begin_exam = 0

        self.cnt = 0  # 用于判断考试开始 10帧

        self.stopped = False
        self.center = [0, 0]
        # self.trace_path = []
        self.dtw_list2 = Deque()

        self.start_time = cv2.getTickCount()
        try:
            self.cap = cv2.VideoCapture(self.cam_num, 0 + cv2.CAP_DSHOW)
        except Exception as e:
            ShareInfo.logger.info('摄像头2画面获取失败(视频线程类)')
            ShareInfo.logger.error(e)

        # **********徐
        self.pre_center = self.center  # 画面中没有颜色区域时用
        self.pre_area = [0, 0, 1, 1]
        self.working = True
        self.video_writer = None

        # 贺·重置变量
        self.pre_isTrue = False

        self.sum_l = 0
        self.num_l = 0
        self.err_l = 0

        # 贺、添加是否暂停的两个变量
        self.paused = False  # 控制视频采集暂停
        self.is_collecting = False  # 控制是否在采集阶段，只有在采集阶段才监听空格
        self.countdown_active = False  # 是否处于倒计时状态（结束暂停后启动倒计时）
        self.total_pause_time = 0  # 总暂停时长（单位：秒）
        self.pause_start_time = 0  # 暂停开始时间
        self.countdown_time = 3        # 倒计时时长3秒
        self.countdown_start = 0       # 倒计时开始的时间戳


class WebcamStreamTrain1(QThread):
    getArea1 = pyqtSignal(object)
    getInfo1 = pyqtSignal(str)
    getRegion = pyqtSignal(int)

    def __init__(self, ui, camera_label, cam_num, width, height, parent=None):
        super(WebcamStreamTrain1, self).__init__(parent)
        self.ui = ui
        self.camera_label = camera_label
        self.cam_num = cam_num
        self.btn_save_flag = 0
        self.width = width
        self.height = height
        self.color_pick = 0
        # 一个是点数，一个是在方框内的点数
        self.count_number = 0
        self.region_number = 0
        self.stopped = False
        self.center = [0, 0]
        # self.trace_path = []
        self.regionflag = 2

        self.start_time = cv2.getTickCount()

        # self.dtw_list1 = Deque()
        self.region_list2 = Deque()

        try:
            self.cap = cv2.VideoCapture(self.cam_num, 0 + cv2.CAP_DSHOW)
        except Exception as e:
            ShareInfo.logger.info('摄像头1画面获取失败(视频线程类)')
            ShareInfo.logger.error(e)

        # **********徐
        self.pre_center = self.center
        self.pre_area = [0, 0, 1, 1]
        self.working = True  # 是否终止摄像头线程
        ShareInfo.camx_h_location = 0  # 初始化电子围栏中心位置
        ShareInfo.camx_w_location = 0
        self.hint_count = 0  # 超出电子围栏的提示信息
        self.video_writer = None

        #贺·为了解决偏移引入的4个变量
        self.pre_isTrue = False

        self.sum_l = 0
        self.num_l = 0
        self.err_l = 0

        # 贺、添加是否暂停的两个变量
        self.paused = False  # 控制视频采集暂停
        self.is_collecting = False  # 控制是否在采集阶段，只有在采集阶段才监听空格
        self.countdown_active = False  # 是否处于倒计时状态（结束暂停后启动倒计时）
        # 记录暂停总时长
        self.total_pause_time = 0  # 总暂停时长（单位：秒）
        self.pause_start_time = 0  # 暂停开始时间
        self.countdown_time = 3        # 倒计时时长3秒
        self.countdown_start = 0       # 倒计时开始的时间戳

    def run(self):
        str1 = "成功打开摄像头"
        self.getInfo1.emit(str1)

        if self.cap.isOpened() is False:
            self.getInfo1.emit("请检测相机与电脑是否连接正确!")

        # 读取帧速率fps
        else:
            self.cap.set(cv2.CAP_PROP_FPS, 30)
            fps_input_stream = int(self.cap.get(cv2.CAP_PROP_FPS))

            str1 = "视频帧速率: {}".format(fps_input_stream)
            self.getInfo1.emit(str1)

            self.cap.set(3, 1280)
            self.cap.set(4, 720)
            frame_height = self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
            frame_width = self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)

            str1 = f"视频宽：{frame_width}和视频高：{frame_height}"
            self.getInfo1.emit(str1)

            while self.working:
                flag, frame = self.cap.read()
                if flag is False:
                    self.getInfo1.emit("未能读取到新的视频帧!")
                    self.stopped = True
                    self.cap = cv2.VideoCapture(self.cam_num, 0 + cv2.CAP_DSHOW)
                    self.cap.set(3, 1280)
                    self.cap.set(4, 720)
                else:
                    # cv2.rectangle(frame, (320, 180), (960, 540), (255, 255, 0), 1)
                    cv2.circle(frame, (640, 360), 3, (0, 0, 255), thickness=4)
                    if self.color_pick:
                        area = ()
                        if self.num_l < m_num_l:
                            show1, self.center, area, self.regionflag, over_flag, isTrue = matchTrain1(frame,
                                                                                                       self.center,
                                                                                                       area,
                                                                                                       self.width,
                                                                                                       self.height,
                                                                                                       self.pre_center,
                                                                                                       self.pre_area,
                                                                                                       self.pre_isTrue,
                                                                                                       m_max_l)
                        else:
                            show1, self.center, area, self.regionflag, over_flag, isTrue = matchTrain1(frame,
                                                                                                       self.center,
                                                                                                       area,
                                                                                                       self.width,
                                                                                                       self.height,
                                                                                                       self.pre_center,
                                                                                                       self.pre_area,
                                                                                                       self.pre_isTrue,
                                                                                                       self.sum_l / self.num_l)

                        self.pre_center = self.center
                        self.pre_area = area
                        self.pre_isTrue = isTrue

                        if len(area) >= 4:
                            mlen = np.sqrt((area[2] / 2) ** 2 + (area[3] / 2) ** 2)
                            if self.num_l < m_num_l:
                                self.sum_l += mlen
                                self.num_l += 1
                            else:
                                if self.sum_l / self.num_l + 20 > mlen > self.sum_l / self.num_l - 20:
                                    self.sum_l = self.sum_l + mlen
                                    self.num_l += 1
                                    self.err_l = 0
                                else:
                                    self.err_l += 1
                                if self.err_l > m_err_l:
                                    self.sum_l = 0
                                    self.num_l = 0
                                    self.err_l = 0

                        # self.count_number = self.count_number + 1
                        # if self.regionflag == 1: self.region_number = self.region_number + 1  # 计数
                        if over_flag and self.hint_count == 0:
                            self.getInfo1.emit("警告：电子围栏超出画面区域")
                            # hint_count用于控制是否显示超出围栏区域的警告信息
                            self.hint_count = 1
                        # 艾灸位置作为轨迹坐标填入结果中
                        # self.trace_path.append(self.center)

                        if self.region_list2.size() < 15:
                            # 队尾增加元素
                            self.region_list2.addTail(self.regionflag)
                        else:
                            self.getRegion.emit(self.region_list2.getSum())
                            # 出队
                            self.region_list2.removeHead()
                            self.region_list2.removeHead()
                            self.region_list2.removeHead()
                            self.region_list2.removeHead()
                            self.region_list2.removeHead()
                            self.region_list2.removeHead()
                            self.region_list2.removeHead()

                        if self.paused:
                            if not self.countdown_active:
                                show1 = draw_paused_overlay(show1)
                            else:
                                elapsed = cv2.getTickCount() - self.countdown_start
                                remaining = self.countdown_time - int(elapsed / cv2.getTickFrequency())
                                if remaining > 0:
                                    show1 = draw_countdown_overlay(show1, remaining)
                                else:
                                    self.countdown_active = False
                                    self.paused = False
                                    # 更新总暂停时间
                                    pt = (cv2.getTickCount() - self.pause_start_time) / cv2.getTickFrequency()
                                    self.total_pause_time += pt
                                    self.getInfo1.emit(f"本次暂停{round(pt,2)}s,录制继续")
                        # 是否存视频和轨迹
                        if self.btn_save_flag == 1:
                            self.video_writer.write(show1)  # 存视频
                            # 存轨迹数据
                            if self.regionflag == 1:
                                self.getArea1.emit((area, self.paused))
                            # if area:
                            #     w = area[2]
                            #     KNOWN_WIDTH = 2.5
                            #     f = 714
                            #     dist = distance_to_camera(KNOWN_WIDTH, f, w)
                            #     if self.dtw_list1.size() < 10:
                            #         self.dtw_list1.addTail(round(dist))
                            #     else:
                            #         self.dtw_list1.removeHead()
                            #         self.dtw_list1.removeHead()
                            #         self.dtw_list1.removeHead()
                            #         self.dtw_list1.removeHead()
                            #         self.dtw_list1.removeHead()
                        # 计时
                        now_time = cv2.getTickCount()
                        count = (now_time - self.start_time) / cv2.getTickFrequency()
                        count = round(count, 2)
                        cv2.putText(show1, r"time:" + str(count), (300, 60), cv2.FONT_HERSHEY_PLAIN, 4, (0, 0, 255), 3)
                        # 显示画面
                        show1 = add_text(frame, "空格：暂停/开始")
                        # show1 = cv2.cvtColor(show1, cv2.COLOR_BGR2RGB)
                        showImage1 = QtGui.QImage(show1.data, show1.shape[1], show1.shape[0],
                                                  QtGui.QImage.Format_RGB888)

                        self.camera_label.setPixmap(QtGui.QPixmap.fromImage(showImage1))
                        self.camera_label.setScaledContents(True)

                    else:
                        show1 = add_text(frame, "空格：暂停/开始")
                        # show1 = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                        showImage1 = QtGui.QImage(show1.data, show1.shape[1], show1.shape[0],
                                                  QtGui.QImage.Format_RGB888)

                        self.camera_label.setPixmap(QtGui.QPixmap.fromImage(showImage1))
                        self.camera_label.setScaledContents(True)
            # grade = round(min(100, 100 * self.region_number / self.count_number), 2)
            # self.ui.edit_trace2_5.clear()
            # self.ui.edit_trace2_5.appendPlainText("水平画面轨迹{}%在围栏内".format(grade))
            # self.ui.edit_trace2_5.appendPlainText("区域得分:{}分".format(grade))

    def toggle_pause(self):
        """
        切换暂停/继续状态，只在采集状态下生效
        """
        if self.is_collecting:
            if not self.paused:
                self.paused = True
                self.pause_start_time = cv2.getTickCount()
                self.getInfo1.emit("录制暂停")
            elif self.countdown_active:
                pass
            else:
                self.countdown_active = True
                self.countdown_start = cv2.getTickCount()  # 使用高精度计时器启动倒计时

    # 距离计算函数
    def distance_to_camera(self, knownWidth, focalLength, perWidth):
        return (knownWidth * focalLength) / perWidth

    def stop(self):
        self.working = False

    def init_again(self, camera_label, cam_num, width, height):
        self.camera_label = camera_label
        self.cam_num = cam_num
        self.btn_save_flag = 0
        self.width = width
        self.height = height
        self.color_pick = 0

        self.stopped = False
        self.center = [0, 0]
        # self.trace_path = []
        self.regionflag = 2

        self.start_time = cv2.getTickCount()

        # self.dtw_list1 = Deque()
        self.region_list2 = Deque()

        try:
            self.cap = cv2.VideoCapture(self.cam_num, 0 + cv2.CAP_DSHOW)
        except Exception as e:
            ShareInfo.logger.info('摄像头1画面获取失败(视频线程类)')
            ShareInfo.logger.error(e)

        # **********徐
        self.pre_center = self.center
        self.pre_area = [0, 0, 1, 1]
        self.working = True  # 是否终止摄像头线程
        ShareInfo.camx_h_location = 0  # 初始化电子围栏中心位置
        ShareInfo.camx_w_location = 0
        self.hint_count = 0  # 超出电子围栏的提示信息
        self.video_writer = None

        # 贺·重置变量
        self.pre_isTrue = False

        self.sum_l = 0
        self.num_l = 0
        self.err_l = 0

        # 贺、添加是否暂停的两个变量
        self.paused = False  # 控制视频采集暂停
        self.is_collecting = False  # 控制是否在采集阶段，只有在采集阶段才监听空格
        self.countdown_active = False  # 是否处于倒计时状态（结束暂停后启动倒计时）
        self.total_pause_time = 0  # 总暂停时长（单位：秒）
        self.pause_start_time = 0  # 暂停开始时间
        self.countdown_time = 3        # 倒计时时长3秒
        self.countdown_start = 0       # 倒计时开始的时间戳

class WebcamStreamTrain2(QThread):
    getArea2 = pyqtSignal(object)
    getInfo2 = pyqtSignal(str)
    timeCount = pyqtSignal(str)
    getRegion = pyqtSignal(int)

    def __init__(self, ui, camera_label, cam_num, width, height, parent=None):
        super(WebcamStreamTrain2, self).__init__(parent)
        self.ui = ui
        self.camera_label = camera_label
        self.cam_num = cam_num

        self.width = width
        self.height = height
        self.btn_save_flag = 0
        self.regionflag = 2
        self.region_list2 = Deque()
        self.color_pick = 0
        self.begin_exam = 0
        # 一个是点数，一个是在方框内的点数
        self.count_number = 0
        self.region_number = 0
        self.cnt = 0  # 用于判断是否可以开始考试 10帧

        self.stopped = False
        self.center = [0, 0]
        # self.trace_path = []
        self.dtw_list2 = Deque()

        self.start_time = cv2.getTickCount()

        try:
            self.cap = cv2.VideoCapture(self.cam_num, 0 + cv2.CAP_DSHOW)
        except Exception as e:
            ShareInfo.logger.info('摄像头2画面获取失败(视频线程类)')
            ShareInfo.logger.error(e)

        # **********徐
        self.pre_center = self.center
        self.pre_area = [0, 0, 1, 1]
        self.working = True
        ShareInfo.camy_h_location = 0  # 初始化电子围栏中心位置
        ShareInfo.camy_w_location = 0
        self.hint_count = 0  # 超出电子围栏的提示信息
        self.video_writer = None

        # 贺·判断上一帧是否有效
        self.pre_isTrue = False
        # 贺·判断识别扩散长度总和，个数，错误次数
        # 用总和除以个数得平均
        # 错误次数用于判断是否重新计算
        self.sum_l = 0
        self.num_l = 0
        self.err_l = 0

        # 贺、添加是否暂停的两个变量
        self.paused = False  # 控制视频采集暂停
        self.is_collecting = False  # 控制是否在采集阶段，只有在采集阶段才监听空格
        self.countdown_active = False  # 是否处于倒计时状态（结束暂停后启动倒计时）
        # 记录暂停总时长
        self.total_pause_time = 0  # 总暂停时长（单位：秒）
        self.pause_start_time = 0  # 暂停开始时间
        self.countdown_time = 3        # 倒计时时长3秒
        self.countdown_start = 0       # 倒计时开始的时间戳

    def run(self):

        if self.cap.isOpened() is False:
            str1 = "获取相机失败！"
            self.getInfo2.emit(str1)

        # 读取帧速率fps
        else:
            self.cap.set(cv2.CAP_PROP_FPS, 30)
            fps_input_stream = int(self.cap.get(cv2.CAP_PROP_FPS))
            str1 = "视频帧速率: {}".format(fps_input_stream)
            self.getInfo2.emit(str1)
            self.cap.set(3, 1280)
            self.cap.set(4, 720)
            frame_height = self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
            frame_width = self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)
            str1 = f"视频宽：{frame_width}和视频高：{frame_height}"
            self.getInfo2.emit(str1)

            while self.working:
                flag, frame = self.cap.read()

                if flag is False:
                    self.getInfo2.emit("未能获取到新的视频帧")
                    self.stopped = True
                    self.cap = cv2.VideoCapture(self.cam_num, 0 + cv2.CAP_DSHOW)
                    self.cap.set(3, 1280)
                    self.cap.set(4, 720)

                else:
                    # cv2.rectangle(frame, (320, 180), (960, 540), (255, 255, 0), 1)
                    # 固定在中心点位置画个圆心
                    cv2.circle(frame, (640, 360), 3, (0, 0, 255), thickness=4)
                    if self.color_pick:
                        area = ()
                        if self.num_l < m_num_l:
                            show1, self.center, area, self.regionflag, over_flag, isTrue = matchTrain2(frame,
                                                                                                       self.center,
                                                                                                       area, self.width,
                                                                                                       self.height,
                                                                                                       self.pre_center,
                                                                                                       self.pre_area,
                                                                                                       self.pre_isTrue,
                                                                                                       m_max_l)
                        else:
                            show1, self.center, area, self.regionflag, over_flag, isTrue = matchTrain2(frame,
                                                                                                       self.center,
                                                                                                       area,
                                                                                                       self.width,
                                                                                                       self.height,
                                                                                                       self.pre_center,
                                                                                                       self.pre_area,
                                                                                                       self.pre_isTrue,
                                                                                                       self.sum_l / self.num_l)
                        self.pre_center = self.center
                        self.pre_area = self.pre_area
                        self.pre_isTrue = isTrue

                        if len(area) >= 4:
                            mlen = np.sqrt((area[2] / 2) ** 2 + (area[3] / 2) ** 2)
                            if self.num_l < m_num_l:
                                self.sum_l += mlen
                                self.num_l += 1
                            else:
                                if self.sum_l / self.num_l + 20 > mlen > self.sum_l / self.num_l - 20:
                                    self.sum_l = self.sum_l + mlen
                                    self.num_l += 1
                                    self.err_l = 0
                                else:
                                    self.err_l += 1
                                if self.err_l > m_err_l:
                                    self.sum_l = 0
                                    self.num_l = 0
                                    self.err_l = 0

                        # self.count_number = self.count_number + 1
                        # if self.regionflag == 1: self.region_number = self.region_number + 1  # 计数
                        # 电子围栏太大超出页面，给出提醒
                        if over_flag and self.hint_count == 0:
                            self.getInfo2.emit("警告：电子围栏超出画面区域")
                            self.hint_count = 1

                        # self.trace_path.append(self.center)
                        if self.region_list2.size() < 15:
                            self.region_list2.addTail(self.regionflag)
                        else:
                            self.getRegion.emit(self.region_list2.getSum())
                            self.region_list2.removeHead()
                            self.region_list2.removeHead()
                            self.region_list2.removeHead()
                            self.region_list2.removeHead()
                            self.region_list2.removeHead()
                            self.region_list2.removeHead()
                            self.region_list2.removeHead()

                        if self.paused:
                            if not self.countdown_active:
                                show1 = draw_paused_overlay(show1)
                            else:
                                elapsed = cv2.getTickCount() - self.countdown_start
                                remaining = self.countdown_time - int(elapsed / cv2.getTickFrequency())
                                if remaining > 0:
                                    show1 = draw_countdown_overlay(show1, remaining)
                                else:
                                    self.countdown_active = False
                                    self.paused = False
                                    # 更新总暂停时间
                                    pt = (cv2.getTickCount() - self.pause_start_time) / cv2.getTickFrequency()
                                    self.total_pause_time += pt
                                    self.getInfo2.emit(f"本次暂停{round(pt,2)}s,录制继续")

                        # 存视频和轨迹
                        if self.btn_save_flag == 1:
                            self.video_writer.write(show1)
                            if self.regionflag == 1:
                                self.getArea2.emit((area,self.paused))

                        if area:
                            w = area[2]
                            KNOWN_WIDTH = 2.2
                            f = 714
                            dist = distance_to_camera(KNOWN_WIDTH, f, w)
                            if self.dtw_list2.size() < 10:
                                self.dtw_list2.addTail(round(dist))

                            else:
                                self.cnt += 1
                                # 这里为什么只去前5个？我觉得是学长随意弄的
                                self.dtw_list2.removeHead()
                                self.dtw_list2.removeHead()
                                self.dtw_list2.removeHead()
                                self.dtw_list2.removeHead()
                                self.dtw_list2.removeHead()

                                if self.begin_exam == 1:
                                    if self.cnt == 10:
                                        self.begin_exam = 0
                                        self.getInfo2.emit("开始考试！")
                                else:
                                    self.cnt = 0

                        now_time = cv2.getTickCount()
                        count = (now_time - self.start_time) / cv2.getTickFrequency()
                        count = round(count, 2)
                        if not self.paused:
                            self.timeCount.emit(str(count-round(self.total_pause_time, 2)))
                        cv2.putText(show1, r"time:" + str(count), (300, 60), cv2.FONT_HERSHEY_PLAIN, 4, (0, 0, 255), 3)
                        show1 = add_text(frame, "空格：暂停/开始")
                        # show1 = cv2.cvtColor(show1, cv2.COLOR_BGR2RGB)
                        showImage1 = QtGui.QImage(show1.data, show1.shape[1], show1.shape[0],
                                                  QtGui.QImage.Format_RGB888)

                        self.camera_label.setPixmap(QtGui.QPixmap.fromImage(showImage1))
                        self.camera_label.setScaledContents(True)
                        # 可能造成2-3秒的时间暂停
                        # time.sleep(0.01)
                    else:
                        show1 = add_text(frame, "空格：暂停/开始")
                        # show1 = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                        showImage1 = QtGui.QImage(show1.data, show1.shape[1], show1.shape[0],
                                                  QtGui.QImage.Format_RGB888)

                        self.camera_label.setPixmap(QtGui.QPixmap.fromImage(showImage1))
                        self.camera_label.setScaledContents(True)
            # grade = round(min(100, 100 * self.region_number / self.count_number), 2)
            # self.ui.edit_trace1_5.clear()
            # self.ui.edit_trace1_5.appendPlainText("垂直画面轨迹{}%在围栏内".format(grade))
            # self.ui.edit_trace1_5.appendPlainText("区域得分:{}分".format(grade))

    def stop(self):
        self.working = False  # 用来终止run()中的while循环

    def toggle_pause(self):
        """
        切换暂停/继续状态，只在采集状态下生效
        """
        if self.is_collecting:
            if not self.paused:
                self.paused = True
                self.pause_start_time = cv2.getTickCount()
                self.getInfo2.emit("录制暂停")
            elif self.countdown_active:
                pass
            else:
                self.countdown_active = True
                self.countdown_start = cv2.getTickCount()  # 使用高精度计时器启动倒计时

    # 距离计算函数
    def distance_to_camera(self, knownWidth, focalLength, perWidth):
        return (knownWidth * focalLength) / perWidth

    def init_again(self, camera_label, cam_num, width, height):
        self.camera_label = camera_label
        self.cam_num = cam_num

        self.width = width
        self.height = height
        self.btn_save_flag = 0
        self.regionflag = 2
        self.region_list2 = Deque()
        self.color_pick = 0
        self.begin_exam = 0

        self.cnt = 0  # 用于判断是否可以开始考试 10帧

        self.stopped = False
        self.center = [0, 0]
        # self.trace_path = []
        self.dtw_list2 = Deque()

        self.start_time = cv2.getTickCount()

        try:
            self.cap = cv2.VideoCapture(self.cam_num, 0 + cv2.CAP_DSHOW)
        except Exception as e:
            ShareInfo.logger.info('摄像头2画面获取失败(视频线程类)')
            ShareInfo.logger.error(e)

        # **********徐
        self.pre_center = self.center
        self.pre_area = [0, 0, 1, 1]
        self.working = True
        ShareInfo.camy_h_location = 0  # 初始化电子围栏中心位置
        ShareInfo.camy_w_location = 0
        self.hint_count = 0  # 超出电子围栏的提示信息
        self.video_writer = None

        # 贺·重置变量
        self.pre_isTrue = False

        self.sum_l = 0
        self.num_l = 0
        self.err_l = 0

        # 贺、添加是否暂停的两个变量
        self.paused = False  # 控制视频采集暂停
        self.is_collecting = False  # 控制是否在采集阶段，只有在采集阶段才监听空格
        self.countdown_active = False  # 是否处于倒计时状态（结束暂停后启动倒计时）
        self.total_pause_time = 0  # 总暂停时长（单位：秒）
        self.pause_start_time = 0  # 暂停开始时间
        self.countdown_time = 3        # 倒计时时长3秒
        self.countdown_start = 0       # 倒计时开始的时间戳

class video_stream(QThread):
    def __init__(self, ui, basePath, parent=None):
        # 引入父类成员变量
        super(video_stream, self).__init__(parent)
        # 局部变量
        self.speed_flag = 1
        self.ui = ui
        self.stopped = False
        # 指定父类窗口部件、对话框使用的标题、默认打开后显示的目录(即告诉它从哪一级目录开始)、右下角的文件过滤器
        self.videoName, _ = QFileDialog.getOpenFileName(self.ui, "Open", basePath, "*.avi;;*.mp4;;All Files(*)")
        # 如果用户没有选择视频或者文件不存在，isOpened()就是false
        if self.videoName == "":
            self.stopped = True
        else:
            self.cap = cv2.VideoCapture(self.videoName)
            # 文件不存在
            if not self.cap.isOpened():
                self.stopped = True
        # “”为用户取消
        # if self.videoName != "":
        #     # import cv2
        #     # cap = cv2.VideoCapture('2.mp4')  # 读取视频
        #     # while cap.isOpened():  # 当视频被打开时：
        #     #     ret, frame = cap.read()  # 读取视频，读取到的某一帧存储到frame，若是读取成功，ret为True，反之为False
        #     #     if ret:  # 若是读取成功
        #     #         cv2.imshow('frame', frame)  # 显示读取到的这一帧画面
        #     #         key = cv2.waitKey(25)  # 等待一段时间，并且检测键盘输入
        #     #         if key == ord('q'):  # 若是键盘输入'q',则退出，释放视频
        #     #             cap.release()  # 释放视频
        #     #             break
        #     #     else:
        #     #         cap.release()
        #     # cv2.destroyAllWindows()  # 关闭所有窗口
        #     self.cap = cv2.VideoCapture(self.videoName)
        # else:
        #     self.stopped=True

    def run(self):
        ShareInfo.logger.info("本地视频线程run")
        # 视频确认加载
        while self.stopped is False and self.cap.isOpened():
            # 按帧读取视频，返回值ret是布尔型，正确读取则返回True，读取失败或读取视频结尾则会返回False。
            # frame为每一帧的图像，这里图像是三维矩阵，即frame.shape = (640,480,3)，读取的图像为BGR格式
            ret, self.frame = self.cap.read()
            if ret:
                if self.speed_flag == 1:
                    QThread.msleep(80)
                elif self.speed_flag == 2:
                    QThread.msleep(40)
                else:
                    QThread.msleep(20)
                frame = self.frame

                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                height, width, bytesPerComponent = frame.shape
                bytesPerLine = bytesPerComponent * width
                q_image = QtGui.QImage(frame.data, width, height, bytesPerLine,
                                       QtGui.QImage.Format_RGB888).scaled(self.ui.label_show.width(),
                                                                          self.ui.label_show.height())
                self.ui.label_show.setPixmap(QtGui.QPixmap.fromImage(q_image))
            else:
                # 也可能是视频播放完成，所以退出
                self.stopped = True
                # 关闭视频
                self.cap.release()
            if self.stopped == True:
                break
