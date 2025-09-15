import re
import shutil
import subprocess
import sys
import time
import os
import cv2
from PyQt5 import QtCore, QtWidgets
from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *
from PyQt5.QtMultimedia import QMediaPlayer, QMediaContent
from PyCameraList.camera_device import list_video_devices
import pandas as pd
from click import pause

from InputDialog import InputDialog
from Menu2 import WebcamStream1, WebcamStream2, video_stream, WebcamStreamTrain1, WebcamStreamTrain2
from Menu3 import Menu3, QAction
from getScore import getScore
from share import ShareInfo
from media_load import LoadMedia
from save_data import read_csv_file, create_csv_file, Exam_type
from ui_main import Ui_MainWindow
from myvideowidget import myVideoWidget
import numpy as np
import save_data

color_limit1 = []
color_limit2 = []


class Win_Main(QMainWindow, Ui_MainWindow):
    def __init__(self):
        #创建实例
        super(Win_Main, self).__init__()
        self.logger = logging.getLogger(__name__)  # 初始化logger

        # 李，新加的
        filepath1 = os.path.join('test_data', 'type.csv')
        self.filepath1 = filepath1
        # 贺，绑定空格键实现暂停
        self.shortcut_toggle = None

        # 从文件中加载ui
        self.setupUi(self)
        self.uname = "admin"
        ShareInfo.logger.info("进入首页")
        ShareInfo.logger.debug("初始化主窗口界面")

        # 显示摄像头画面的label
        self.label_show.setCursor(Qt.CrossCursor)
        self.label_show1.setCursor(Qt.CrossCursor)
        self.label_show_2.setCursor(Qt.CrossCursor)
        self.label_show1_2.setCursor(Qt.CrossCursor)
        # 训练模式
        self.label_show_3.setCursor(Qt.CrossCursor)
        self.label_show1_3.setCursor(Qt.CrossCursor)

        self.setWindowFlags(QtCore.Qt.WindowMinimizeButtonHint |  # 使能最小化按钮
                            QtCore.Qt.WindowCloseButtonHint)  # 使能关闭按钮
        self.stackedWidget.setCurrentIndex(0)  # 默认打开首页

        self.listWidget.setWordWrap(True)
        # 右侧菜单选项
        self.btn_menu1.clicked.connect(self.display_menu)
        self.btn_menu0.clicked.connect(self.display_menu)
        self.btn_menu2.clicked.connect(self.display_menu)
        self.btn_menu3.clicked.connect(self.display_menu)
        self.btn_menu4.clicked.connect(self.display_menu)
        self.btn_menu5.clicked.connect(self.display_menu)
        ShareInfo.logger.debug("绑定菜单按钮事件")

        # 贺·删除了下拉框，改为输入框输入难度
        # self.distance_Box.addItems(['中等', '简单', '困难', '困难+', '困难++'])
        self.DisFlag = 25  # 默认难度为25
        self.distance_Box.setText(str(self.DisFlag))

        self.examfile = "test_data/type.csv"  # 灸法种类表
        self.exam_type = Exam_type(self.examfile)  # 定义手法存储类!
        exam_type_value, typedes, examtime = self.exam_type.show_exam()  # 名称 描述 考试时长（3个都是列表类型）
        # camera_select_list=['内置','外接1','外接2']

        # 各个页面的下拉菜单
        self.exam_Box.addItems(exam_type_value)
        self.exam_Box_1.addItems(exam_type_value)
        self.exam_Box_2.addItems(exam_type_value)
        self.exam_Box_3.addItems(exam_type_value)
        self.exam_Box_4.addItems(exam_type_value)
        self.exam_Box_5.addItems(exam_type_value)
        self.exam_Box_6.addItems(exam_type_value)
        ShareInfo.logger.debug("初始化考试科目下拉菜单")

        self.exam_text = ""  # 考试/训练时选择的科目
        self.filePath = ""  # 标准轨迹csv文件路径
        self.filePathImgDir = ""  # 标准视频所在文件夹（非完整路径）
        self.filePath_test = ""  # 考试/训练轨迹csv文件路径
        self.filePath_testImgDir = ""  # 考试/训练视频所在文件夹（非完整路径）

        self.repeat = 0  # 不重复
        # 实例化线程对象
        self.btn_video_flag = 1  # 是否打开本地视频
        # self.btn_camera_flag = 1  # 摄像头当前状态，0 摄像头处于开启；1 摄像头处于关闭
        self.begin_exam = 0  # 是否开始录入/考试/训练 0-未开始，1-已开始，并不是开始摄像头，是开始考试
        self.list1 = []  # 记录摄像头1获取到的轨迹
        self.list2 = []  # 记录摄像头2获取到的轨迹
        self.InputorExam = 0  # 科目录入/考试中心/训练中心， 1-科目录入 2-考试中心 3-训练中心
        self.thread_start = 0  # 摄像头是否开启，0-关闭 1-开启

        self.btn_cam_start.clicked.connect(self.cam_start)  # 考试中心-启动摄像头
        self.btn_cam_start_2.clicked.connect(self.cam_start)  # 考试中心-训练（围栏）模式启动摄像头
        self.btn_cam_start_3.clicked.connect(self.cam_start)  # 训练中心-启动摄像头

        self.btn_examstart.clicked.connect(self.exam_start_init)  # 考试中心-校验摄像头
        self.btn_trainstart.clicked.connect(self.exam_start_init)  # 考试中心-训练（围栏）模式-开始校验
        self.btn_trainstart_2.clicked.connect(self.exam_start_init)  # 训练中心-开始校验

        self.btn_stopExam.clicked.connect(lambda: self.reboot(2))  # 考试中心-关闭摄像头
        self.btn_stopTrain.clicked.connect(lambda: self.reboot(5))  # 考试中心-训练（围栏）模式-关闭摄像头
        self.btn_stopTrain_2.clicked.connect(lambda: self.reboot(6))  # 训练中心-关闭摄像头

        self.btn_exchange.clicked.connect(self.cam_exchange)  # 考试中心-切换摄像头
        self.btn_exchange_2.clicked.connect(self.cam_exchange)  # 考试中心-训练（围栏）模式切换摄像头
        self.btn_exchange_3.clicked.connect(self.cam_exchange)  # 训练中心-切换摄像头

        # 艾灸宽度选择
        self.btn_wide_0.clicked.connect(self.wide_change)
        self.btn_wide_6.clicked.connect(self.wide_change)
        self.btn_wide_2.clicked.connect(self.wide_change)

        # 考试模式和训练模式进行切换
        self.btn_examStudy.clicked.connect(self.examTotrain)#前往训练模式
        self.btn_backExam.clicked.connect(self.trainToexam)#返回考试模式
        self.mode = 0  # 考试模式：0，训练模式：1
        self.btn_video1.clicked.connect(self.button_load_video_click)  # 加载视频
        self.btn_speed.clicked.connect(self.btn_speed_click)  # 调节倍速
        self.btn_speed.setEnabled(False)
        # 训练模式的宽高选择框
        self.spinBox_width.setPrefix("w: ")  # 考试中心-训练模式
        self.spinBox_width.setValue(100)
        self.spinBox_width.textChanged.connect(self.SpinBoxWidthChanged)
        self.spinBox_height.setPrefix("h: ")
        self.spinBox_height.setValue(100)
        self.spinBox_height.textChanged.connect(self.SpinBoxHeightChanged)
        self.spinBox_width_2.setPrefix("w: ")
        self.spinBox_width_2.setValue(100)
        self.spinBox_width_2.textChanged.connect(self.SpinBoxWidthChanged)
        self.spinBox_height_2.setPrefix('h: ')
        self.spinBox_height_2.setValue(100)
        self.spinBox_height_2.textChanged.connect(self.SpinBoxHeightChanged)
        self.spinBox_width_3.setPrefix("w: ")  # 训练中心
        self.spinBox_width_3.setValue(100)
        self.spinBox_width_3.textChanged.connect(self.SpinBoxWidthChanged)
        self.spinBox_height_3.setPrefix("h: ")
        self.spinBox_height_3.setValue(100)
        self.spinBox_height_3.textChanged.connect(self.SpinBoxHeightChanged)
        self.spinBox_width_4.setPrefix("w: ")
        self.spinBox_width_4.setValue(100)
        self.spinBox_width_4.textChanged.connect(self.SpinBoxWidthChanged)
        self.spinBox_height_4.setPrefix('h: ')
        self.spinBox_height_4.setValue(100)
        self.spinBox_height_4.textChanged.connect(self.SpinBoxHeightChanged)

        # self.color_Box.currentIndexChanged.connect(self.itemChange)  # 更改色彩选择
        # self.color_Box_2.currentIndexChanged.connect(self.itemChange2)  # 更改色彩选择
        # self.exam_Box.activated.connect(self.examChange)  # 考试中心-选择科目
        # self.exam_Box_2.activated.connect(self.examChange2)  # 科目录入-查看科目
        # self.exam_Box_5.activated.connect(self.trainChange)  # 训练模式-选择科目
        self.exam_Box_3.activated.connect(self.examChange3)  # 个人中心-选择科目
        self.exam_Box_4.activated.connect(self.examDeleteChange)  # 选择删除手法
        self.btn_examdelete.clicked.connect(self.examDelete)  # 确认删除该科目

        # self.distance_Box.currentIndexChanged.connect(self.isDist)  # 考试难度：简单，中等，困难（现在是输入框，不需要了）

        self.btn_trace.clicked.connect(self.getTrace)  # 获得得分分析
        self.btn_trace2.clicked.connect(self.getTrace2)  # 获得围栏得分分析

        # self.btn_getTrace.clicked.connect(self.show3D)  # 保存、绘制3d图
        # self.btn_pwd_change.clicked.connect(self.changePwd)

        self.btn_inputInfo.clicked.connect(self.examEdit)  # 编辑录入科目
        self.btn_inputRepeat.clicked.connect(self.inputRepeat)  # 选择录入重复次数
        self.inputflag = 0
        self.btn_camerastart.clicked.connect(self.cam_start_init)  # 科目录入-开启摄像头
        self.btn_inputexchange.clicked.connect(self.cam_exchange)  # 科目录入-切换摄像头

        self.btn_inputstart.clicked.connect(self.exam_start_init)  # 科目录入-开始校验
        self.btn_inputstop.clicked.connect(self.newStop)  # 科目录入-结束录入

        self.btn_show.clicked.connect(self.plot_trace)  # 绘制坐标变化图

        # 下方6个事MenuBar，即上方菜单选项
        self.actionindex = QAction(self.menuBar)
        self.actionindex.triggered.connect(self.display_menu)
        self.actionindex.setText("首页")
        self.menuBar.addAction(self.actionindex)

        self.actionexam = QAction(self.menuBar)
        self.actionexam.triggered.connect(self.display_menu)
        self.actionexam.setText("考试中心")
        self.menuBar.addAction(self.actionexam)

        self.actiongetscore = QAction(self.menuBar)
        self.actiongetscore.triggered.connect(self.display_menu)
        self.actiongetscore.setText("考试分析")
        self.menuBar.addAction(self.actiongetscore)

        self.actiontraincenter = QAction(self.menuBar)
        self.actiontraincenter.triggered.connect(self.display_menu)
        self.actiontraincenter.setText("训练中心")
        self.menuBar.addAction(self.actiontraincenter)

        self.actionme = QAction(self.menuBar)
        self.actionme.triggered.connect(self.display_menu)
        self.actionme.setText("个人中心")
        self.menuBar.addAction(self.actionme)

        self.actionexit = QAction(self.menuBar)
        self.actionexit.triggered.connect(self.onSignOut)
        self.actionexit.setText("退出")
        self.menuBar.addAction(self.actionexit)

        # 不同具体管是什么，将groupBox理解为4个画框，对应界面里的4个轨迹图
        self.plot_score = Menu3(self.groupBox)
        self.plot_score.init_plot()
        self.setMouseTracking(True)
        self.plot_score.plot1.scene().sigMouseMoved.connect(self.mouseMoved1)
        self.plot_score.plot2.scene().sigMouseMoved.connect(self.mouseMoved2)
        self.plot_score.plot3.scene().sigMouseMoved.connect(self.mouseMoved3)
        self.plot_score.plot4.scene().sigMouseMoved.connect(self.mouseMoved4)

        self.plot_type = Menu3(self.groupBox_2)
        self.plot_type.init_plot()
        self.setMouseTracking(True)
        self.plot_type.plot1.scene().sigMouseMoved.connect(self.mouseMoved1)
        self.plot_type.plot2.scene().sigMouseMoved.connect(self.mouseMoved2)
        self.plot_type.plot3.scene().sigMouseMoved.connect(self.mouseMoved3)
        self.plot_type.plot4.scene().sigMouseMoved.connect(self.mouseMoved4)

        # *********************首页播放器（高）
        self.player = QMediaPlayer()
        self.player.setVideoOutput(self.wgt_player_2)  # 让视频在组件名为wgt_player的播放框里播放
        self.changeSlide_pressed = False  # 判断当前进度条识别否被鼠标点击
        self.videoFullScreen = False  # 判断当前widget是否全屏
        self.videoFullScreenWidget = myVideoWidget()  # 创建一个全屏的widget
        self.videoFullScreenWidget.setFullScreen(1)
        self.videoFullScreenWidget.hide()  # 不用的时候隐藏起来

        self.btn_open_2.clicked.connect(self.openVideoFile)  # 打开视频文件按钮
        self.btn_play_2.clicked.connect(self.playVideo)  # play
        self.btn_pause_2.clicked.connect(self.pauseVideo)  # pause
        self.player.positionChanged.connect(self.changeSlides)  # change Slide
        self.videoFullScreenWidget.doubleClickedItem.connect(self.videoDoubleClicked)  # 双击响应
        self.wgt_player_2.doubleClickedItem.connect(self.videoDoubleClicked)  # 双击响应
        self.changeSlide_2.setTracking(False)
        self.changeSlide_2.sliderReleased.connect(self.releaseSlider)
        self.changeSlide_2.sliderPressed.connect(self.pressSlider)
        self.changeSlide_2.sliderMoved.connect(self.moveSlider)
        self.changeSlide_2.ClickedValue.connect(self.clickedSlider)  # 进度条点击跳转

        self.timer = QTimer(self)

        self.color_pick = 0
        self.btn_colorpick.clicked.connect(self.PickColor)  # 考试中心-选择艾条颜色
        self.btn_colorpick_2.clicked.connect(self.PickColor)  # 科目录入-选择艾条颜色
        self.btn_colorpick_3.clicked.connect(self.PickColor)  # 考试中心-训练（围栏）模式-选择艾条颜色
        self.btn_colorpick_4.clicked.connect(self.PickColor)  # 训练中心-选择艾条颜色

        self.num1 = 15  # 与训练模式的超出电子围栏有关
        self.num2 = 15
        # ********************改（饶）
        self.lineEdit1.textChanged.connect(self.onTextChanged)
        self.lineEdit2.textChanged.connect(self.onTextChanged)
        self.lineEdit3.textChanged.connect(self.onTextChanged2)
        self.lineEdit4.textChanged.connect(self.onTextChanged2)
        # ********************* 改（徐）
        self.pre_btn = self.btn_menu1  # 用在高亮显示中，1首页 0科目录入 2考试中心 3考试分析 4个人中心 5考试中心-围栏模式 6训练中心
        self.list_id = []  # 存水平、垂直摄像头的id号，0-水平，1-垂直
        self.id1 = 0  # 两个摄像头的id号,0-水平 1-垂直
        self.id2 = 1
        self.thread1 = None  # 摄像头1线程 录入/考试
        self.thread2 = None  # 摄像头2线程 录入/考试
        self.thread1_train = None  # 训练（因为训练模式的视频类不同，需要传宽高，所以需要另外的两个线程类）
        self.thread2_train = None  # 训练
        self.thread4 = None  # 本地视频线程（不是首页宣传视频）
        self.media = LoadMedia(None)  # 所有的语音通过这个线程实现
        self.chooseRecord.clicked.connect(self.chooseRecordByPath)  # 考试分析-选择考试记录

        # 读取flag
        file_path = 'flag.txt'
        # 打开文件并读取内容
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
            flag = int(content)
            if flag == 1:
                if len(self.list_id) != 2:  # 是否已经获取过两个摄像头id，有过的话就不需要再获取
                    self.get_camera_id()
                    self.logger.info(f"检测到摄像头列表：{self.list_id}")
                if len(self.list_id) == 2:
                    # 先关闭摄像头，再切换摄像头
                    self.cam_stop()
                    temp = self.list_id[0]
                    self.list_id[0] = self.list_id[1]
                    self.list_id[1] = temp
                    self.logger.info("根据flag文件切换摄像头顺序")
                    self.logger.info(f"检测到摄像头列表：{self.list_id}")
                else:
                    QMessageBox.information(self, '警告', '请先连接好摄像头!', QMessageBox.Yes | QMessageBox.No,
                                            QMessageBox.Yes)

    def closeEvent(self, event):
        self.logger.info("用户尝试关闭程序")
        if self.thread_start == 1:
            try:
                # 释放摄像头资源
                self.thread1.cap.release()
                self.thread2.cap.release()
                self.thread_start = 0
                ShareInfo.logger.info('成功释放摄像头资源')
            except Exception as e:
                self.logger.error(f"释放摄像头资源失败：{e}")
        event.accept()  # 允许关闭
        os._exit(0)  # 至此，程序结束，摄像头设备也释放了，安全关闭程序
        # if self.thread_start:
        #     # 提示用户或阻止关闭
        #     QMessageBox.information(self, '提示', '摄像头正在使用中，请先关闭摄像头后关闭程序！',
        #                             QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
        #     ShareInfo.logger.info('摄像头占用，关闭失败')
        #     event.ignore()  # 忽略关闭事件
        # else:
        #     ShareInfo.logger.info('无资源占用，允许关闭')
        #     event.accept()  # 允许关闭


    def PickColor(self):

        if self.thread_start == 1:
            self.timer.timeout.connect(self.mousePress)
            self.timer.start(20)
            self.color_pick = 1
            self.logger.info("开始颜色选择模式")
        else:
            QMessageBox.information(self, '提示', '请先开启摄像头再选择艾条颜色！',
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            self.logger.warning("未开启摄像头时尝试选择颜色")
    # 点击确定颜色后，将确定后的颜色放在右侧的两个label上
    def mousePressEvent(self, event):
        can_change_color_label_show_name_left = ['label_show_5',
                                                 'label_show_2',
                                                 'label_show']
        can_change_color_label_show_name_right = ['label_show1_5',
                                                  'label_show1_2',
                                                  'label_show1']
        global color_limit1
        global color_limit2
        if event.button() == Qt.LeftButton and self.color_pick == 1:

            # if self.mode == 0:
            #     self.thread1.color_pick = 2
            # else:
            #     self.thread1_train.color_pick = 2
            self.color_pick = 2
            # 初始化color_limit1，同时声明为全局变量。为什么color_limit1只记录（h, s, v）中下标为0的位置
            # 设置颜色的代码位置
            # global color_limit1
            color_limit1.append(self.color_hsv[0] - 2)
            color_limit1.append(self.color_hsv[0] + 2)
            # 获取点击的物体（根据鼠标位置）
            # clicked_widget = self.childAt(event.pos())  # 获取点击位置下的控件
            # print(clicked_widget.objectName())
            ShareInfo.logger.info('水平颜色：{}'.format(color_limit1))

            # 水平摄像头取得的颜色，下面3个label对应界面右侧的水平摄像头颜色块
            if self.InputorExam == 1:  # 科目录入
                self.label_color_2left.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                self.thread1.color_pick = 2
                self.btn_colorpick_2.setEnabled(False)
            elif self.InputorExam == 2:
                if self.mode == 0:  # 考试模式
                    self.label_color_left.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                    self.thread1.color_pick = 2
                    self.btn_colorpick.setEnabled(False)
                else:  # 训练模式
                    self.label_color_left_2.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                    self.thread1_train.color_pick = 2
                    self.btn_colorpick_3.setEnabled(False)
            else:  # 训练中心
                self.label_color_left_3.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                self.thread1_train.color_pick = 2
                self.btn_colorpick_4.setEnabled(False)
        elif event.button() == Qt.LeftButton and self.color_pick == 2:
            self.timer.stop()
            self.color_pick = 3

            # global color_limit2
            color_limit2.append(self.color_hsv[0] - 2)
            color_limit2.append(self.color_hsv[0] + 2)
            # clicked_widget = self.childAt(event.pos())  # 获取点击位置下的控件
            # print(clicked_widget.objectName())
            ShareInfo.logger.info('垂直颜色：{}'.format(color_limit2))

            # 垂直摄像头取得的颜色，下面3个label对应界面右侧的垂直摄像头颜色块
            if self.InputorExam == 1:
                self.label_color_2right.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                self.thread2.color_pick = 2
            elif self.InputorExam == 2:
                if self.mode == 0:
                    self.label_color_right.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                    self.thread2.color_pick = 2
                else:
                    self.label_color_right_2.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                    self.thread2_train.color_pick = 2
            else:
                self.label_color_right_3.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                self.thread2_train.color_pick = 2

            self.media.text = LoadMedia("已选择艾灸条颜色，请点击开始校验，听到考试指令后开始操作！")
            self.media.start()
            #感觉这里让主线程阻塞非常不合理啊，画面会卡顿一秒非常不美观
            time.sleep(1)
        # 贺、增加可以方便更改颜色
        elif event.button() == Qt.LeftButton and self.color_pick == 3:
            clicked_widget = self.childAt(event.pos())  # 获取点击位置下的控件
            name = clicked_widget.objectName()
            if name in can_change_color_label_show_name_left:
                x = QCursor.pos().x()
                y = QCursor.pos().y()
                pixmap = QApplication.primaryScreen().grabWindow(QApplication.desktop().winId(), x, y, 1, 1)
                image = pixmap.toImage()
                color = QColor(image.pixel(0, 0))
                r, g, b = color.red(), color.green(), color.blue()
                self.color_hsv = self.rgb2hsv(r, g, b)
                self.strRGB = '%d,%d,%d' % (r, g, b)
                # 贺、清除电子围栏和之前的颜色数据
                ShareInfo.camx_h_location = 0
                ShareInfo.camx_w_location = 0
                color_limit1.clear()
                color_limit1.append(self.color_hsv[0] - 2)
                color_limit1.append(self.color_hsv[0] + 2)
                # 获取点击的物体（根据鼠标位置）
                clicked_widget = self.childAt(event.pos())  # 获取点击位置下的控件
                print(clicked_widget.objectName())
                ShareInfo.logger.info('水平颜色：{}'.format(color_limit1))

                # 水平摄像头取得的颜色，下面3个label对应界面右侧的水平摄像头颜色块
                if self.InputorExam == 1:  # 科目录入
                    self.label_color_2left.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                    self.thread1.color_pick = 2
                    self.btn_colorpick_2.setEnabled(False)
                elif self.InputorExam == 2:
                    if self.mode == 0:  # 考试模式
                        self.label_color_left.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                        self.thread1.color_pick = 2
                        self.btn_colorpick.setEnabled(False)
                    else:  # 训练模式
                        self.label_color_left_2.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                        self.thread1_train.color_pick = 2
                        self.btn_colorpick_3.setEnabled(False)
                else:  # 训练中心
                    self.label_color_left_3.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                    self.thread1_train.color_pick = 2
                    self.btn_colorpick_4.setEnabled(False)
                if self.InputorExam == 1:
                    self.label_color_2.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                elif self.InputorExam == 2:
                    if self.mode == 0:
                        self.label_color.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                    else:
                        self.label_color_3.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                else:
                    self.label_color_4.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                self.media.text = "已重新选择艾灸条颜色，请点击开始校验，听到考试指令后开始操作！"
                self.media.start()
            elif name in can_change_color_label_show_name_right:
                x = QCursor.pos().x()
                y = QCursor.pos().y()
                pixmap = QApplication.primaryScreen().grabWindow(QApplication.desktop().winId(), x, y, 1, 1)
                image = pixmap.toImage()
                color = QColor(image.pixel(0, 0))
                r, g, b = color.red(), color.green(), color.blue()
                self.color_hsv = self.rgb2hsv(r, g, b)
                self.strRGB = '%d,%d,%d' % (r, g, b)
                # 贺、清除电子围栏和之前的颜色数据
                ShareInfo.camy_h_location = 0
                ShareInfo.camy_w_location = 0
                color_limit2.clear()
                color_limit2.append(self.color_hsv[0] - 2)
                color_limit2.append(self.color_hsv[0] + 2)
                # clicked_widget = self.childAt(event.pos())  # 获取点击位置下的控件
                # print(clicked_widget.objectName())
                ShareInfo.logger.info('垂直颜色：{}'.format(color_limit2))

                # 垂直摄像头取得的颜色，下面3个label对应界面右侧的垂直摄像头颜色块
                if self.InputorExam == 1:
                    self.label_color_2right.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                    self.thread2.color_pick = 2
                elif self.InputorExam == 2:
                    if self.mode == 0:
                        self.label_color_right.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                        self.thread2.color_pick = 2
                    else:
                        self.label_color_right_2.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                        self.thread2_train.color_pick = 2
                else:
                    self.label_color_right_3.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                    self.thread2_train.color_pick = 2
                if self.InputorExam == 1:
                    self.label_color_2.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                elif self.InputorExam == 2:
                    if self.mode == 0:
                        self.label_color.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                    else:
                        self.label_color_3.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                else:
                    self.label_color_4.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
                self.media.text = "已重新选择艾灸条颜色，请点击开始校验，听到考试指令后开始操作！"
                self.media.start()
    # 实时展示取色器取到的颜色
    def mousePress(self):
        x = QCursor.pos().x()
        y = QCursor.pos().y()
        pixmap = QApplication.primaryScreen().grabWindow(QApplication.desktop().winId(), x, y, 1, 1)
        image = pixmap.toImage()
        color = QColor(image.pixel(0, 0))
        r, g, b = color.red(), color.green(), color.blue()
        self.color_hsv = self.rgb2hsv(r, g, b)
        self.strRGB = '%d,%d,%d' % (r, g, b)

        # 实时展示取色器取到的颜色
        if self.InputorExam == 1:
            self.label_color_2.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
        elif self.InputorExam == 2:
            if self.mode == 0:
                self.label_color.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
            else:
                self.label_color_3.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))
        else:
            self.label_color_4.setStyleSheet('background-color:rgb(%s)' % (self.strRGB))

    # RGB转为HSV
    def rgb2hsv(self, r, g, b):
        hsv = []
        r, g, b = r / 255.0, g / 255.0, b / 255.0
        mx = max(r, g, b)
        mn = min(r, g, b)
        m = mx - mn
        if mx == mn:
            h = 0
        elif mx == r:
            if g >= b:
                h = ((g - b) / m) * 60
            else:
                h = ((g - b) / m) * 60 + 360
        elif mx == g:
            h = ((b - r) / m) * 60 + 120
        elif mx == b:
            h = ((r - g) / m) * 60 + 240
        if mx == 0:
            s = 0
        else:
            s = m / mx
        v = mx
        H = h / 2
        S = s * 255.0
        V = v * 255.0
        H = round(H)
        S = round(S)
        V = round(V)
        hsv.append(H)
        hsv.append(S)
        hsv.append(V)
        return hsv

    # mouseMoved1-4跟轨迹显示有关
    def mouseMoved1(self, evt):  # 鼠标显示坐标
        if self.plot_score.plot1.plotItem.vb.mapSceneToView(evt):
            mousePoint = self.plot_score.plot1.plotItem.vb.mapSceneToView(evt)
            self.plot_score.plot1.setTitle(
                "<span style='font-size: 10pt; color: red'>水平摄像头 x坐标:%0.2f, <span style='color: red'> y:%0.2f</span>" %
                (mousePoint.x(), mousePoint.y()))
        else:
            self.plot_score.plot1.setTitle("front_x")

        if self.plot_type.plot1.plotItem.vb.mapSceneToView(evt):
            mousePoint = self.plot_type.plot1.plotItem.vb.mapSceneToView(evt)
            self.plot_type.plot1.setTitle(
                "<span style='font-size: 10pt; color: red'>水平摄像头 x坐标 x:%0.2f, <span style='color: red'> y:%0.2f</span>" %
                (mousePoint.x(), mousePoint.y()))
        else:
            self.plot_type.plot1.setTitle("front_x")

    def mouseMoved2(self, evt):  # 鼠标显示坐标
        if self.plot_score.plot2.plotItem.vb.mapSceneToView(evt):
            mousePoint = self.plot_score.plot2.plotItem.vb.mapSceneToView(evt)
            self.plot_score.plot2.setTitle(
                "<span style='font-size: 10pt; color: red'>水平摄像头 y坐标 x:%0.2f, <span style='color: red'> y:%0.2f</span>" %
                (mousePoint.x(), mousePoint.y()))

        if self.plot_type.plot2.plotItem.vb.mapSceneToView(evt):
            mousePoint = self.plot_type.plot2.plotItem.vb.mapSceneToView(evt)
            self.plot_type.plot2.setTitle(
                "<span style='font-size: 10pt; color: red'>水平摄像头 y坐标 x:%0.2f, <span style='color: red'> y:%0.2f</span>" %
                (mousePoint.x(), mousePoint.y()))

    def mouseMoved3(self, evt):  # 鼠标显示坐标
        if self.plot_score.plot3.plotItem.vb.mapSceneToView(evt):
            mousePoint = self.plot_score.plot3.plotItem.vb.mapSceneToView(evt)
            self.plot_score.plot3.setTitle(
                "<span style='font-size: 10pt; color: red'>垂直摄像头 y坐标 x:%0.2f, <span style='color: red'> y:%0.2f</span>" %
                (mousePoint.x(), mousePoint.y()))
        if self.plot_type.plot3.plotItem.vb.mapSceneToView(evt):
            mousePoint = self.plot_type.plot3.plotItem.vb.mapSceneToView(evt)
            self.plot_type.plot3.setTitle(
                "<span style='font-size: 10pt; color: red'>垂直摄像头 x坐标 x:%0.2f, <span style='color: red'> y:%0.2f</span>" %
                (mousePoint.x(), mousePoint.y()))

    def mouseMoved4(self, evt):  # 鼠标显示坐标
        if self.plot_score.plot4.plotItem.vb.mapSceneToView(evt):
            mousePoint = self.plot_score.plot4.plotItem.vb.mapSceneToView(evt)
            self.plot_score.plot4.setTitle(
                "<span style='font-size: 10pt; color: red'>速度 mm/s x:%0.2f, <span style='color: red'> y:%0.2f</span>" %
                (mousePoint.x(), mousePoint.y()))

        if self.plot_type.plot4.plotItem.vb.mapSceneToView(evt):
            mousePoint = self.plot_type.plot4.plotItem.vb.mapSceneToView(evt)
            self.plot_type.plot4.setTitle(
                "<span style='font-size: 10pt; color: red'>垂直摄像头 y坐标 x:%0.2f, <span style='color: red'> y:%0.2f</span>" %
                (mousePoint.x(), mousePoint.y()))

    # 找出一个列表中的最小值和最大值
    def min_max(self, x):
        return [round(round(i - min(x)) / (1.0 * (max(x) - min(x))), 2) for i in x]

    # 读取标准轨迹数据，绘制轨迹图
    def plot_standard(self, filepath):
        self.plot_type.plot1.clear()
        self.plot_type.plot2.clear()
        self.plot_type.plot3.clear()
        self.plot_type.plot4.clear()
        # 读取数据
        length, x1, y1, x2, y2, d1, d2 = read_csv_file(filepath)  # 绿色为参考数据
        # 标准速度的计算
        # 要用4个维度的其中一个维度来表示速度，其中，第3维度忽略，那么就要取3个维度中位移幅度最大的维度来表示，所以取3个list的最大最小值之差作比较
        standard_range_x1 = max(x1) - min(x1)
        standard_range_y1 = max(y1) - min(y1)
        standard_range_y2 = max(y2) - min(y2)
        standard_speed_list = []
        d = 200  # 灸条离摄像头的距离
        if standard_range_x1 >= standard_range_y1 and standard_range_x1 > standard_range_y2:
            standard_speed_list = x1
            d = d1[0]
        elif standard_range_y1 > standard_range_x1 and standard_range_y1 > standard_range_y2:
            standard_speed_list = y1
            d = d1[0]
        else:
            standard_speed_list = y2
            d = d2[0]
        # 计算差值
        standard_speed_list2 = []
        for i in range(1, length):
            standard_speed_list2.append(abs(standard_speed_list[i] - standard_speed_list[i - 1]))
        standard_speed_list2[0] = 0
        standard_convert_para = d / 801.54
        standard_speed_list2 = [x * standard_convert_para * 4.35 for x in standard_speed_list2]
        # 黄色为代考核数据
        center_x = [0, 700]
        bottom = [0, 0]
        real_d1 = min(d1)
        real_d2 = min(d2)
        focalLength = 801.54  # 焦距
        convert_para_d1 = real_d1 / focalLength
        convert_para_d2 = real_d2 / focalLength
        for i in range(length):
            x1[i] = x1[i] * convert_para_d1  # 转化成距离的x1
        for i in range(length):
            y1[i] = y1[i] * convert_para_d1  # 转化成距离的y1
        for i in range(length):
            x2[i] = x2[i] * convert_para_d2  # 转化成距离的x2
        for i in range(length):
            y2[i] = y2[i] * convert_para_d2  # 转化成距离的y2
        self.plot_type.plot1.setLabel('bottom', '采样点')
        self.plot_type.plot1.setLabel('left', '毫米')
        self.plot_type.plot2.setLabel('bottom', '采样点')
        self.plot_type.plot2.setLabel('left', '毫米')
        self.plot_type.plot3.setLabel('bottom', '采样点')
        self.plot_type.plot3.setLabel('left', '毫米')
        self.plot_type.plot4.setLabel('bottom', '采样点')
        self.plot_type.plot4.setLabel('left', 'mm/s')
        self.plot_type.plot1.setRange(yRange=[0, 700])  # 设置y轴范围为100-700
        self.plot_type.plot2.setRange(yRange=[0, 700])  # 设置y轴范围为100-700
        self.plot_type.plot3.setRange(yRange=[0, 700])  # 设置y轴范围为100-700
        self.plot_type.plot4.setRange(yRange=[0, 100])  # 设置y轴范围为100-700

        self.plot_type.plot1.plot(bottom, center_x, pen=self.plot_type.pen2, symbolBrush=(255, 255, 0),
                                  name="cam1_x")  # 参考线
        self.plot_type.plot2.plot(bottom, center_x, pen=self.plot_score.pen2, symbolBrush=(255, 255, 0),
                                  name="cam1_x")  # 参考线
        self.plot_type.plot3.plot(bottom, center_x, pen=self.plot_score.pen2, symbolBrush=(255, 255, 0),
                                  name="cam1_x")  # 参考线

        self.plot_type.plot4.plot(bottom, center_x, pen=self.plot_score.pen2, symbolBrush=(255, 255, 0),
                                  name="cam1_x")  # 参考线

        self.plot_type.plot1.plot(x1, pen=self.plot_type.pen1, symbolBrush=(0, 255, 0), symbol='o', symbolSize=5,
                                  name="cam1_x",
                                  data="only symbol")

        self.plot_type.plot2.plot(y1, pen=self.plot_type.pen1, symbolBrush=(0, 255, 0), symbol='o', symbolSize=5,
                                  name="cam1_y",
                                  data="only symbol")

        self.plot_type.plot3.plot(y2, pen=self.plot_type.pen1, symbolBrush=(0, 255, 0), symbol='o', symbolSize=5,
                                  name="cam2_x",
                                  data="only symbol")
        self.plot_type.plot4.plot(standard_speed_list2, pen=self.plot_score.pen4_1, symbolBrush=(255, 0, 0), symbol='o',
                                  symbolSize=2,
                                  name="cam2_y",
                                  data="only symbol")

    # plot_trace函数用于读取考试或训练过程中记录的轨迹数据，画轨迹图
    def plot_trace(self):
        self.plot_score.plot1.clear()
        self.plot_score.plot2.clear()
        self.plot_score.plot3.clear()
        self.plot_score.plot4.clear()
        self.btn_trace.setEnabled(True)
        self.btn_trace2.setEnabled(True)

        # 读取数据
        length2, test_x1, test_y1, test_x2, test_y2, test_d1, test_d2 = read_csv_file(self.filePath_test)
        center_x = [0, 700]
        bottom = [0, 0]

        # /* 改 **********饶

        # 速度的计算
        # 要用4个维度的其中一个维度来表示速度，其中，第3维度忽略，那么就要取3个维度中位移幅度最大的维度来表示，所以取3个list的最大最小值之差作比较
        range_x1 = max(test_x1) - min(test_x1)
        range_y1 = max(test_y1) - min(test_y1)
        range_y2 = max(test_y2) - min(test_y2)
        speed_list = []
        d = 200  # 灸条离摄像头的距离
        if range_x1 >= range_y1 and range_x1 > range_y2:
            speed_list = test_x1
            d = test_d1[0]
        elif range_y1 > range_x1 and range_y1 > range_y2:
            speed_list = test_y1
            d = test_d1[0]
        else:
            speed_list = test_y2
            d = test_d2[0]
        # 计算差值
        speed_list2 = []
        for i in range(1, length2):
            speed_list2.append(abs(speed_list[i] - speed_list[i - 1]))
        speed_list2[0] = 0
        convert_para = d / 801.54
        speed_list2 = [x * convert_para * 4.35 for x in speed_list2]

        # 像素距离和实际距离的转换
        # 距离是根据实时检测艾条框的大小和焦距来计算的，艾条全部被框住，检测出的距离是最小的，也是最真实的
        real_test_d1 = min(test_d1)
        real_test_d2 = min(test_d2)
        focalLength = 801.54  # 焦距
        convert_para_test_d1 = real_test_d1 / focalLength
        convert_para_test_d2 = real_test_d2 / focalLength
        for i in range(length2):
            test_x1[i] = test_x1[i] * convert_para_test_d1  # 转化成距离的test_x1
        for i in range(length2):
            test_y1[i] = test_y1[i] * convert_para_test_d1  # 转化成距离的test_y1
        for i in range(length2):
            test_x2[i] = test_x2[i] * convert_para_test_d2  # 转化成距离的test_x2
        for i in range(length2):
            test_y2[i] = test_y2[i] * convert_para_test_d2  # 转化成距离的test_y2
        self.plot_score.plot1.setLabel('bottom', '采样点')
        self.plot_score.plot1.setLabel('left', '毫米')
        self.plot_score.plot2.setLabel('bottom', '采样点')
        self.plot_score.plot2.setLabel('left', '毫米')
        self.plot_score.plot3.setLabel('bottom', '采样点')
        self.plot_score.plot3.setLabel('left', '毫米')
        self.plot_score.plot4.setLabel('bottom', '采样点')
        self.plot_score.plot4.setLabel('left', 'mm/s')
        self.plot_score.plot1.setRange(yRange=[0, 700])  # 设置y轴范围为100-700
        self.plot_score.plot2.setRange(yRange=[0, 700])  # 设置y轴范围为100-700
        self.plot_score.plot3.setRange(yRange=[0, 700])  # 设置y轴范围为100-700
        self.plot_score.plot4.setRange(yRange=[0, 100])  # 设置y轴范围为100-700
        self.plot_score.plot1.plot(bottom, center_x, pen=self.plot_score.pen2, symbolBrush=(255, 255, 0),
                                   name="cam1_x")  # 参考线
        self.plot_score.plot1.plot(test_x1, pen=self.plot_score.pen1, symbolBrush=(255, 255, 0), symbol='o',
                                   symbolSize=5,
                                   name="cam1_x",
                                   data="only symbol")  # 前置x坐标

        self.plot_score.plot2.plot(test_y1, pen=self.plot_score.pen1, symbolBrush=(255, 255, 0), symbol='o',
                                   symbolSize=5,
                                   name="cam1_y",
                                   data="only symbol")  # 前置y坐标

        self.plot_score.plot2.plot(bottom, center_x, pen=self.plot_score.pen2, symbolBrush=(255, 255, 0),
                                   name="cam1_x")  # 参考线

        self.plot_score.plot3.plot(test_y2, pen=self.plot_score.pen1, symbolBrush=(255, 255, 0), symbol='o',
                                   symbolSize=5,
                                   name="cam2_x",
                                   data="only symbol")  # 上摄x坐标
        self.plot_score.plot3.plot(bottom, center_x, pen=self.plot_score.pen2, symbolBrush=(255, 255, 0),
                                   name="cam1_x")  # 参考线

        self.plot_score.plot4.plot(speed_list2, pen=self.plot_score.pen4_1, symbolBrush=(255, 0, 0), symbol='o',
                                   symbolSize=2,
                                   name="cam2_y",
                                   data="only symbol")  # 上摄y坐标
        self.plot_score.plot4.plot(bottom, center_x, pen=self.plot_score.pen4_1, symbolBrush=(255, 255, 0),
                                   name="cam1_x")  # 参考线

        length, x1, y1, x2, y2, d1, d2 = read_csv_file(self.filePath)  # 绿色为参考数据
        # 标准速度的计算
        # 要用4个维度的其中一个维度来表示速度，其中，第3维度忽略，那么就要取3个维度中位移幅度最大的维度来表示，所以取3个list的最大最小值之差作比较
        standard_range_x1 = max(x1) - min(x1)
        standard_range_y1 = max(y1) - min(y1)
        standard_range_y2 = max(y2) - min(y2)
        standard_speed_list = []
        d = 200  # 灸条离摄像头的距离
        if standard_range_x1 >= standard_range_y1 and standard_range_x1 > standard_range_y2:
            standard_speed_list = x1
            d = d1[0]
        elif standard_range_y1 > standard_range_x1 and standard_range_y1 > standard_range_y2:
            standard_speed_list = y1
            d = d1[0]
        else:
            standard_speed_list = y2
            d = d2[0]
        # 计算差值
        standard_speed_list2 = []
        for i in range(1, length):
            standard_speed_list2.append(abs(standard_speed_list[i] - standard_speed_list[i - 1]))
        standard_speed_list2[0] = 0
        standard_convert_para = d / 801.54
        standard_speed_list2 = [x * standard_convert_para * 4.35 for x in standard_speed_list2]
        y_max = max(max(speed_list2), max(standard_speed_list2))
        if y_max > 100:
            self.plot_score.plot4.setRange(yRange=[0, y_max])  # 根据速度最大值调整y轴范围
        # 距离是根据实时检测艾条框的大小和焦距来计算的，艾条全部被框住，检测出的距离是最小的，也是最真实的
        real_d1 = min(d1)
        real_d2 = min(d2)
        focalLength = 801.54  # 焦距
        convert_para_d1 = real_d1 / focalLength
        convert_para_d2 = real_d2 / focalLength
        for i in range(length):
            x1[i] = x1[i] * convert_para_d1  # 转化成距离的x1
        for i in range(length):
            y1[i] = y1[i] * convert_para_d1  # 转化成距离的y1
        for i in range(length):
            x2[i] = x2[i] * convert_para_d2  # 转化成距离的x2
        for i in range(length):
            y2[i] = y2[i] * convert_para_d2  # 转化成距离的y2

        self.plot_score.plot1.plot(x1, pen=self.plot_score.pen1, symbolBrush=(0, 255, 0), symbol='o', symbolSize=5,
                                   name="cam1_x",
                                   data="only symbol")

        self.plot_score.plot2.plot(y1, pen=self.plot_score.pen1, symbolBrush=(0, 255, 0), symbol='o', symbolSize=5,
                                   name="cam1_y",
                                   data="only symbol")

        self.plot_score.plot3.plot(y2, pen=self.plot_score.pen1, symbolBrush=(0, 255, 0), symbol='o', symbolSize=5,
                                   name="cam2_x",
                                   data="only symbol")
        self.plot_score.plot4.plot(standard_speed_list2, pen=self.plot_score.pen4_2, symbolBrush=(0, 255, 0),
                                   symbol='o', symbolSize=2,
                                   name="cam2_y",
                                   data="only symbol")

    # ************改（徐）
    # 高亮显示：清除前一个按钮高亮，设置当前按钮高亮
    # 参数：前一按钮，当前按钮
    def highLight(self, pre_btn, cur_btn):
        # 获得pre_btn的样式，
        s1 = pre_btn.styleSheet()
        # 通过正则表达式匹配background或background-color属性
        if re.search('background.*;|background-color.*;', s1):
            # search()得到的值是match类型，通过group()函数获取匹配到的字符串
            s1 = s1.replace(re.search('background.*;|background-color.*;', s1).group(0), '')
        # 获得cur_btn的样式
        s2 = cur_btn.styleSheet()
        if re.search('background.*;|background-color.*;', s2):
            s2 = s2.replace(re.search('background.*;|background-color.*;', s2).group(0), '')

        pre_btn.setStyleSheet(s1 + "background:rgb(47, 62, 69);")  # 复原
        cur_btn.setStyleSheet(s2 + "background:rgba(240,240,240,100);")  # 高亮

    # 菜单切换
    def display_menu(self):
        # sender()的使用：当多个组件与同一个函数连接时，可用信号槽来判断当前是那个组件触发了函数
        sender = self.sender()

        if sender.text() == "首页":
            # 高亮显示
            self.highLight(self.pre_btn, self.btn_menu1)
            self.pre_btn = self.btn_menu1  # 更新前一按钮
            self.stackedWidget.setCurrentIndex(0)

            # ************首页宣传视频双击放大和进度改变（高）
            self.changeSlide_pressed = False  # 判断当前进度条识别否被鼠标点击
            self.videoFullScreen = False  # 判断当前widget是否全屏
            self.videoFullScreenWidget = myVideoWidget()  # 创建一个全屏的widget
            self.videoFullScreenWidget.setFullScreen(1)
            self.videoFullScreenWidget.hide()  # 不用的时候隐藏起来

            self.btn_open_2.clicked.connect(self.openVideoFile)  # 打开视频文件按钮
            self.btn_play_2.clicked.connect(self.playVideo)  # play
            self.btn_pause_2.clicked.connect(self.pauseVideo)  # pause
            self.player.positionChanged.connect(self.changeSlides)  # change Slide
            self.videoFullScreenWidget.doubleClickedItem.connect(self.videoDoubleClicked)  # 双击响应
            self.wgt_player_2.doubleClickedItem.connect(self.videoDoubleClicked)  # 双击响应
            self.changeSlide_2.setTracking(False)
            self.changeSlide_2.sliderReleased.connect(self.releaseSlider)
            self.changeSlide_2.sliderPressed.connect(self.pressSlider)
            self.changeSlide_2.sliderMoved.connect(self.moveSlider)
            self.changeSlide_2.ClickedValue.connect(self.clickedSlider)  # 进度条点击跳转

        elif sender.text() == "科目录入":
            self.InputorExam = 1
            if len(self.list_id) != 2:  # 是否已经获取过摄像头id，有过的话就不需要再获取
                self.get_camera_id()
            # 是否连接了两个摄像头
            if len(self.list_id) != 2:
                QMessageBox.information(self, '警告', '请检查两个摄像头是否全部连接到电脑!!',
                                        QMessageBox.Yes | QMessageBox.No,
                                        QMessageBox.Yes)
                self.logger.warning("科目录入时未检测到两个摄像头")
            # 暂停首页视频的播放
            if self.player.state() == 1:
                self.player.pause()

            if self.uname == "admin":
                # 高亮显示
                self.highLight(self.pre_btn, self.btn_menu0)
                self.pre_btn = self.btn_menu0  # 更新前一按钮
                self.stackedWidget.setCurrentIndex(1)

                QMessageBox.information(self, '录入流程',
                                        '专家您好!请您先点击：选择录入科目，选择录入科目后，再点击开启摄像头，听到语言提示后进行相关手法录入！!',
                                        QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            else:
                QMessageBox.information(self, '无法访问', '{}用户没有该操作权限!'.format(self.uname),
                                        QMessageBox.Yes | QMessageBox.No,
                                        QMessageBox.Yes)
            self.btn_inputstop.setEnabled(False)

        elif sender.text() == "考试中心":
            self.InputorExam = 2
            self.mode = 0  # 切换至考试模式
            if len(self.list_id) != 2:  # 是否已经获取过两个摄像头id，有过的话就不需要再获取
                self.get_camera_id()
            # 两个摄像头？
            if len(self.list_id) != 2:
                QMessageBox.information(self, '警告', '请检查两个摄像头是否全部连接到电脑!!',
                                        QMessageBox.Yes | QMessageBox.No,
                                        QMessageBox.Yes)
            # 首页视频暂停
            if self.player.state() == 1:
                self.player.pause()
            # 高亮显示
            self.highLight(self.pre_btn, self.btn_menu2)
            self.pre_btn = self.btn_menu2  # 更新前一按钮
            self.stackedWidget.setCurrentIndex(2)

        elif sender.text() == "考试分析":
            # 首页视频暂停
            if self.player.state() == 1:
                self.player.pause()
            # 高亮显示
            self.highLight(self.pre_btn, self.btn_menu3)
            self.pre_btn = self.btn_menu3  # 更新前一按钮
            self.stackedWidget.setCurrentIndex(3)

            # 清楚文本框和绘图区域内容
            self.edit_score.clear()
            self.chooseRecord.setText("选择考试记录")
            self.chooseRecord.setStyleSheet("font-size: 22px;")
            self.plot_score.plot1.clear()
            self.plot_score.plot2.clear()
            self.plot_score.plot3.clear()
            self.plot_score.plot4.clear()
            self.btn_show.setEnabled(False)
            self.btn_trace.setEnabled(False)
            self.btn_trace2.setEnabled(False)

        elif sender.text() == '训练中心':
            self.InputorExam = 3
            if len(self.list_id) != 2:  # 是否已经获取过两个摄像头id，有过的话就不需要再获取
                self.get_camera_id()
            # 两个摄像头？
            if len(self.list_id) != 2:
                QMessageBox.information(self, '警告', '请检查两个摄像头是否全部连接到电脑!!',
                                        QMessageBox.Yes | QMessageBox.No,
                                        QMessageBox.Yes)
            # 首页视频暂停
            if self.player.state() == 1:
                self.player.pause()
            # 高亮显示
            self.highLight(self.pre_btn, self.btn_menu5)
            self.pre_btn = self.btn_menu5  # 更新前一按钮
            self.stackedWidget.setCurrentIndex(6)

        elif sender.text() == "个人中心":
            if self.player.state() == 1:
                self.player.pause()
            # 高亮显示
            self.highLight(self.pre_btn, self.btn_menu4)
            self.pre_btn = self.btn_menu4  # 更新前一按钮
            self.stackedWidget.setCurrentIndex(4)

            self.edit_score_2.clear()
            self.label_user.setText(self.uname)

    # ************首页宣传视频双击放大和进度改变（高）
    def clickedSlider(self, position):
        if self.player.duration() > 0:  # 开始播放后才允许进行跳转
            video_position = int((position / 100) * self.player.duration())
            self.player.setPosition(video_position)
        else:
            self.changeSlide.setValue(0)

    def moveSlider(self, position):
        if self.player.duration() > 0:  # 开始播放后才允许进行拖动进度条
            video_position = int((position / 100) * self.player.duration())
            self.player.setPosition(video_position)

    def pressSlider(self):
        self.changeSlide_pressed = True

    def releaseSlider(self):
        self.changeSlide_pressed = False

    def changeSlides(self, position):
        if not self.changeSlide_pressed:  # 进度条被鼠标点击时不更新
            self.vidoeLength = self.player.duration() + 0.1
            self.changeSlide_2.setValue(round((position / self.vidoeLength) * 100))

    def videoDoubleClicked(self):
        if self.player.duration() > 0:  # 开始播放后才允许进行全屏操作
            # 是全屏，退出全屏
            if self.videoFullScreen:
                self.player.pause()
                self.videoFullScreenWidget.hide()
                self.player.setVideoOutput(self.wgt_player_2)
                self.player.play()
                self.videoFullScreen = False
                self.logger.info("退出视频全屏模式")
            # 不是全屏，进入全屏
            else:
                self.player.pause()
                self.videoFullScreenWidget.show()
                self.player.setVideoOutput(self.videoFullScreenWidget)
                self.player.play()
                self.videoFullScreen = True
                self.logger.info("进入视频全屏模式")

    def openVideoFile(self):
        try:
            self.player.setMedia(QMediaContent(QUrl.fromLocalFile('imgs/xuanchuan.mp4')))
            self.player.play()
            self.logger.info("打开首页宣传视频")
        except Exception as e:
            self.logger.error(f"打开宣传视频失败: {e}")
            QMessageBox.warning(self, "错误", "无法打开视频文件")  # 播放视频

    def playVideo(self):
        self.player.play()
        self.logger.info("播放视频")

    def pauseVideo(self):
        self.player.pause()
        self.logger.info("暂停视频")

    # 个人中心-本次考试描述（左下角大文本框）
    def examChange3(self):
        self.edit_score_2.clear()
        # 获取当前在exam_Box_3 中选中的文本
        input_text = self.exam_Box_3.currentText()
        self.logger.info(f"个人中心查看考试详细：{input_text}")
        self.edit_score_2.appendPlainText(input_text + ":")
        description, timecount = self.exam_type.show_des(input_text)
        self.edit_score_2.appendPlainText("描述:" + str(description))
        self.edit_score_2.appendPlainText("操作时长" + str(timecount))
        # 画轨迹图
        filepath = os.path.join('test_data/admin', input_text, '标准', '{}.csv'.format(input_text))
        self.plot_standard(filepath)

    # 新增需求：手法删除列表展示
    def examDeleteChange(self):
        input_text = self.exam_Box_4.currentText()
        self.label_23.setText("选择删除手法为：" + input_text)
        self.logger.info(f"准备删除手法：{input_text}")

    def examDelete(self):
        input_text = self.exam_Box_4.currentText()
        box = QMessageBox.question(self, "提示", "是否删除[{}]手法".format(input_text),
                                   QMessageBox.Yes | QMessageBox.No)
        if box == QMessageBox.Yes:
            # 删除该科目对应文件，标准轨迹表、标准视频，考试和训练不用管
            self.exam_type.refresh_exam(input_text)
            try:
            # *************改（徐）删除admin中imgs和test_data中该科目的标准文件，其他用户不用管
                if os.path.exists(os.path.join('test_data/admin', input_text, '标准')):
                    shutil.rmtree(os.path.join('test_data/admin', input_text, '标准'))
                if os.path.exists(os.path.join('imgs/admin', input_text, '标准')):
                    shutil.rmtree(os.path.join('imgs/admin', input_text, '标准'))
                self.logger.info("删除[{}]方法成功".format(input_text))
            except Exception as e:
                self.logger.error("删除[{}]方法失败: {}".format(input_text, e))
                QMessageBox.warning(self, "错误", "删除失败")
            # 清空下拉框中的所有值
            self.exam_Box.clear()
            self.exam_Box_2.clear()
            self.exam_Box_3.clear()
            self.exam_Box_4.clear()
            self.exam_Box_5.clear()
            self.exam_Box_6.clear()
            exam_type_value, exam_type_des, examtime = self.exam_type.show_exam()

            ShareInfo.logger.info('删除后剩余科目：{}'.format(exam_type_value))

            # 往下拉框中重新加入值
            self.exam_Box.addItems(exam_type_value)
            self.exam_Box_2.addItems(exam_type_value)
            self.exam_Box_3.addItems(exam_type_value)
            self.exam_Box_4.addItems(exam_type_value)
            self.exam_Box_5.addItems(exam_type_value)
            self.exam_Box_6.addItems(exam_type_value)
            self.label_Info.addItems(exam_type_value)
            QMessageBox.information(self, '提示', '已经成功删除[{}]手法!'.format(input_text), QMessageBox.Ok)
        else:
            self.logger.info(f"取消删除手法：{input_text}")
            QMessageBox.information(self, '提示', '取消删除[{}]手法!'.format(input_text), QMessageBox.Ok)

    # 考试评分难度选择
    # 贺·弃用，改为输入框
    def isDist(self):
        pass
        # flag = self.distance_Box.currentText()
        # if flag == "简单":
        #     self.DisFlag = 0
        # elif flag == "中等":
        #     self.DisFlag = 1
        # elif flag == "困难":
        #     self.DisFlag = 2

    # 李，新增需求，编辑科目
    def examEdit(self):
        input_text = self.exam_Box_1.currentText()
        self.logger.info(f"准备修改手法：{input_text}")
        box = QMessageBox.question(self, "提示", "是否修改[{}]手法".format(input_text),
                                   QMessageBox.Yes | QMessageBox.No)
        if box == QMessageBox.Yes:
            ShareInfo.logger.info('开始修改科目')
            description, timecount = self.exam_type.show_des(input_text)
            name, ok1 = QInputDialog.getText(self, "灸法名称", "请输入修改名称:", QLineEdit.Normal, input_text)
            if ok1:
                imgsDir = os.path.join('imgs', self.uname, input_text)  # imgs/用户名/科目名称/标准
                new_imgs_dir = os.path.join('imgs', self.uname, name)
                textDir = os.path.join('test_data', self.uname, input_text)
                new_textDir = os.path.join('test_data', self.uname, name)
                if os.path.exists(new_imgs_dir) and input_text != name:
                    QMessageBox.information(self, '警告', '命名已存在，请先删除或重命名它。',
                                            QMessageBox.Yes | QMessageBox.No,
                                            QMessageBox.Yes)
                    self.logger.warning(f"目标路径 {new_imgs_dir} 已存在，请先删除或重命名它。")
                else:
                    detail, ok2 = QInputDialog.getText(self, "灸法名称", "请输入灸法描述:", QLineEdit.Normal,
                                                       str(description))
                    if ok2:
                        data_info = pd.read_csv(self.filepath1)
                        data_info.loc[data_info["手法名称"] == input_text, "考试时长"] = data_info.loc[
                            data_info["手法名称"] == input_text, "考试时长"]
                        data_info.loc[data_info["手法名称"] == input_text, "手法名称"] = name
                        data_info.loc[data_info["手法名称"] == name, "手法描述"] = detail

                        # 将修改后的DataFrame保存回CSV文件
                        data_info.to_csv(self.filepath1, index=False, columns=['手法名称', '手法描述', '考试时长'])

                        os.rename(imgsDir, new_imgs_dir)
                        os.rename(textDir, new_textDir)
                        # new_dataDir = os.path.join('test_data', self.uname, name, '标准')
                        # os.rename(dataDir, new_dataDir)

                        # 更新下拉菜单
                        self.exam_Box.clear()
                        self.exam_Box_1.clear()
                        self.exam_Box_2.clear()
                        self.exam_Box_3.clear()
                        self.exam_Box_4.clear()
                        self.exam_Box_5.clear()
                        self.exam_Box_6.clear()
                        exam_type_value, exam_type_des, examtime = self.exam_type.show_exam()
                        # 往下拉框中重新加入值
                        self.exam_Box.addItems(exam_type_value)
                        self.exam_Box_1.addItems(exam_type_value)
                        self.exam_Box_2.addItems(exam_type_value)
                        self.exam_Box_3.addItems(exam_type_value)
                        self.exam_Box_4.addItems(exam_type_value)
                        self.exam_Box_5.addItems(exam_type_value)
                        self.exam_Box_6.addItems(exam_type_value)
                        QMessageBox.information(self, '提示', '已经成功修改[{}]手法!'.format(input_text),
                                                QMessageBox.Ok)
                    else:
                        QMessageBox.information(self, '警告', '取消修改!',
                                                QMessageBox.Yes | QMessageBox.No,
                                                QMessageBox.Yes)

    # 罗，新增需求，更换顺序科目录入中的开启摄像头
    def cam_start_init(self):  # 启动摄像头，进行初始化校验，便于录入

        # 2024-8-9新添
        value = 'tmp'
        imgsDir = os.path.join('imgs', self.uname, value, '标准')  # imgs/用户名/科目名称/标准

        if os.path.exists(imgsDir):
            try:
                if self.thread1 is not None:
                    self.thread1.video_writer.release()  # 释放视频写入器
                if self.thread2 is not None:
                    self.thread2.video_writer.release()  # 释放视频写入器
            except Exception as e:
                ShareInfo.logger.error(e)
            shutil.rmtree(imgsDir)  # 删除先前存在的文件夹
        os.makedirs(imgsDir)

        if False:  # self.inputflag == 0:
            QMessageBox.information(self, '提示', '请先选择录入科目，再开启摄像头!'.format(self.uname),
                                    QMessageBox.Yes | QMessageBox.No,
                                    QMessageBox.Yes)
        else:
            if len(self.list_id) != 2:  # 是否已经获取过两个摄像头id，有过的话就不需要再获取
                self.get_camera_id()
            if len(self.list_id) == 2:
                # 两个摄像头的id号
                self.id1 = self.list_id[0]
                self.id2 = self.list_id[1]

                self.list1.clear()
                self.list2.clear()

                # **************改（徐）
                if self.thread1 is None:  # 检查是否存在水平摄像头的线程实例
                    # 如果摄像头的线程实例不存在，则创建一个新的WebcamStream线程实例
                    self.thread1 = WebcamStream1(self, self.label_show_2, self.id1)  # 水平
                    self.thread2 = WebcamStream2(self, self.label_show1_2, self.id2)  # 垂直
                else:  # 线程已经存在
                    ShareInfo.logger.info("我是旧线程")
                    self.thread1.init_again(self.label_show_2, self.id1)
                    self.thread2.init_again(self.label_show1_2, self.id2)

                try:
                    self.thread1.start()
                    self.thread2.start()
                    # 标志变量，表示摄像头已经启动
                    self.thread_start = 1
                    # 设置媒体播放的文本信息
                    self.media.text = "摄像头已开启！请选择艾灸条颜色！"
                    # 启动媒体播放（语音提示）
                    self.media.start()
                except Exception as e:
                    ShareInfo.logger.error('摄像头打开失败！')
                    ShareInfo.logger.error(e)

                # 获取轨迹数据并添加到相应的列表变量中（show这个命名有误）
                self.thread1.getArea1.connect(self.show_area1)
                self.thread2.getArea2.connect(self.show_area2)
                self.logger.info('getArea连接成功')
                # 界面右下角显示摄像头状态
                self.thread1.getInfo1.connect(self.display1)
                self.thread2.getInfo2.connect(self.display2)

                self.btn_camerastart.setText(u"摄像头已开启")
                # 禁用按钮，防止重复操作
                self.btn_camerastart.setEnabled(False)
                self.btn_menu1.setEnabled(False)
                self.btn_menu0.setEnabled(False)
                self.btn_menu2.setEnabled(False)
                self.btn_menu3.setEnabled(False)
                self.btn_menu4.setEnabled(False)
                self.btn_menu5.setEnabled(False)
                self.exam_Box_2.setEnabled(False)
                self.btn_inputstop.setEnabled(True)
                self.btn_inputexchange.setEnabled(False)
                # self.btn_inputInfo.setEnabled(False)
                self.btn_inputRepeat.setEnabled(False)
                self.btn_examdelete.setEnabled(False)
            else:
                QMessageBox.information(self, '警告', '请检查摄像头是否与电脑成功连接!',
                                        QMessageBox.Yes | QMessageBox.No,
                                        QMessageBox.Yes)
                self.logger.error("摄像头未成功连接!")
        ShareInfo.logger.info('成功开启摄像头')

    # 科目录入-正式开始录入
    def newInput(self):

        # 开始录入，记录从此刻开始的艾灸轨迹、速度、高度等数据
        # 清空原有的轨迹数据
        self.logger.info("开始正式录入科目")
        self.list1.clear()
        self.list2.clear()
        # 录入标志位
        self.thread1.btn_save_flag = 1
        self.thread2.btn_save_flag = 1
        self.thread1.total_pause_time = 0
        self.thread2.total_pause_time = 0
        # 开始禁止输入 防止空格暂停出现bug
        self.disable_all_inputs()
        # 允许暂停
        self.thread1.is_collecting = True
        self.thread2.is_collecting = True
        self.shortcut_toggle = QShortcut(QKeySequence("Space"), self)
        self.shortcut_toggle.activated.connect(self.thread1.toggle_pause)
        self.shortcut_toggle.activated.connect(self.thread2.toggle_pause)
        print('开始录入')
        # 记录开始时间
        self.thread1.start_time = cv2.getTickCount()
        self.thread2.start_time = cv2.getTickCount()
        self.start_time = cv2.getTickCount()
        self.begin_exam = 1  # 开始录入标志
        # 语音提示
        self.media.text = "开始录入！"
        self.media.start()

    # 选择重复次数
    def inputRepeat(self):
        # 选择重复录入次数1-n
        # QInputDialog.getInt()函数弹出对话框，提示用户输入一个整数返回两个值，一个是输入的值，一个是是否点击了ok按钮
        self.repeat, ok = QInputDialog.getInt(self, "重复次数", "请输入录入灸法重复次数，默认为1（不重复）\n\n请输入整数:",
                                              1, 1, 100, 2)
        if ok:
            if not self.repeat:
                value = 1
                self.label_InfoCount.setText("重复" + str(value) + "次")
                self.logger.info(f"设置录入重复次数：{self.repeat}")
            else:
                self.label_InfoCount.setText("重复" + str(self.repeat) + "次")
                self.logger.info("取消设置重复次数")
    # 罗，新增需求，更换顺序，科目录入-录入结束
    def newStop(self):
        # 首先停止摄像头和计时器，并记录结束时间
        self.logger.info("结束科目录入")
        end_time = self.stopCameraAndTimer()

        self.thread1.btn_save_flag = 0
        self.thread2.btn_save_flag = 0
        self.thread1.is_collecting = False
        self.thread2.is_collecting = False
        # 重置
        try:
            self.shortcut_toggle.deleteLater()
        except Exception as e:
            self.logger.error(f"删除快捷键失败：{e}")
            pass
        self.shortcut_toggle = None
        # 允许输入
        self.enable_all_inputs()
        self.media.text = "录入结束"
        self.media.start()

        # 计算实际运行时间
        if self.begin_exam:
            if len(self.list1) > len(self.list2):
                pause_time = round(self.thread2.total_pause_time,2)
            else:
                pause_time = round(self.thread1.total_pause_time,2)
            actual_duration = self.calculateActualDuration(end_time) - pause_time
            ShareInfo.logger.info(f"录制实际时长：{actual_duration}")
            ShareInfo.logger.info(f"暂停时间：{pause_time}")
        else:
            actual_duration = 0
        self.thread1.total_pause_time = 0
        self.thread2.total_pause_time = 0

        # 输入录入科目名称和描述
        ShareInfo.logger.info('开始执行科目选择')
        value, ok = QInputDialog.getText(self, "灸法名称", "请输入录入灸法名称:", QLineEdit.Normal, "悬灸")
        if ok and value:
            # 进入保存阶段
            self.handleExamInput(value, actual_duration)
        else:
            ShareInfo.logger.warning("科目名称不为空！")
        self.cleanupAndReset()

    def cleanupAndReset(self):
        self.color_pick = 0
        try:
            # 断开信号连接
            self.thread1.getArea1.disconnect(self.show_area1)
            self.thread2.getArea2.disconnect(self.show_area2)
            self.thread1.getInfo1.disconnect(self.display1)
            self.thread2.getInfo2.disconnect(self.display2)
        except Exception as e:
            ShareInfo.logger.error(f"断开信号连接失败：{e}")
        ShareInfo.logger.info("视频1线程run()完成{}".format(self.thread1.isFinished()))
        ShareInfo.logger.info("视频2线程run()完成{}".format(self.thread2.isFinished()))

        global color_limit1, color_limit2
        color_limit1 = []
        color_limit2 = []

        self.label_show_2.clear()
        self.label_show1_2.clear()
        self.updateUIAfterStop()

    def stopCameraAndTimer(self):
        end_time = cv2.getTickCount()
        if self.timer.isActive():
            self.timer.stop()

        # 停止线程
        self.thread1.stop()
        self.thread2.stop()
        time.sleep(0.5)  # 给线程一些时间来停止
        try:
            # 释放摄像头资源
            self.thread1.cap.release()
            self.thread2.cap.release()
            ShareInfo.logger.info('成功释放摄像头资源')
        except Exception as e:
            ShareInfo.logger.error(f"释放摄像头资源失败：{e}")
        # 清空画面
        self.thread1.camera_label.setPixmap(QPixmap(""))
        self.thread2.camera_label.setPixmap(QPixmap(""))

        return end_time

    def calculateActualDuration(self, end_time):
        duration = (end_time - self.start_time) / cv2.getTickFrequency()
        return round(duration * (self.repeat if self.repeat > 0 else 1), 2)

    def handleExamInput(self, value, actual_duration):
        value = value.replace("/", "_")  # 添加这行代码来替换斜杠，避免字符非法转义
        oldimgsDir = os.path.join('imgs', self.uname, 'tmp')
        imgsDir = os.path.join('imgs', self.uname, value)#存储采集视频的文件夹
        dataDir = os.path.join('test_data', self.uname, value, '标准')#csv文件
        index = self.exam_type.find_exam(value)#返回该炙法在type表中的索引

        if index is None:  # 新手法
            self.handleNewExam(value, oldimgsDir, imgsDir, dataDir)
        else:
            self.handleExistingExam(value, imgsDir, dataDir)

        if self.begin_exam:
            try:
                self.saveExamData(value, actual_duration)
                self.logger.info(f"成功保存科目数据：{value}，时长：{actual_duration}")
            except Exception as e:
                self.logger.error(f"保存科目数据失败：{e}")
                QMessageBox.warning(self, "错误", "保存科目数据失败")
    def handleNewExam(self, value, oldimgsDir, imgsDir, dataDir):
        dialog = InputDialog()
        value1 = "未添加"
        if dialog.exec_():
            value1 = dialog.get_input()
            if not value1:
                value1 = "未添加"
            if value1:
                if os.path.exists(imgsDir):
                    shutil.rmtree(imgsDir)
                    self.logger.debug("删除目录：{}".format(imgsDir))
                if os.path.exists(dataDir):
                    shutil.rmtree(dataDir)
                    self.logger.debug("删除目录：{}".format(dataDir))
                self.handleDirectoryRename(oldimgsDir, imgsDir)
                os.makedirs(dataDir)
        else:
            if os.path.exists(imgsDir):
                shutil.rmtree(imgsDir)
                self.logger.debug("删除目录：{}".format(imgsDir))
            if os.path.exists(dataDir):
                shutil.rmtree(dataDir)
                self.logger.debug("删除目录：{}".format(dataDir))
            self.handleDirectoryRename(oldimgsDir, imgsDir)
            try:
                os.makedirs(dataDir)
                self.logger.debug("创建目录：{}".format(dataDir))
            except Exception as e:
                self.logger.error(f"创建目录失败：{e}")
        self.updateUIForNewExam(value)
        self.filePathImgDir = imgsDir
        self.filePath = os.path.join(dataDir, "{}.csv".format(value))
        self.exam_type.define_exam([value], [value1])
        self.inputflag = 1

    def updateUIForNewExam(self, value):
        self.label_Info.setText(value)
        for box in [self.exam_Box, self.exam_Box_1, self.exam_Box_2, self.exam_Box_3,
                    self.exam_Box_4, self.exam_Box_5, self.exam_Box_6]:
            box.addItem(value)

    def handleDirectoryRename(self, oldDir, newDir):
        if os.path.exists(oldDir):
            try:
                if os.path.exists(newDir):
                    shutil.rmtree(newDir)
                os.rename(oldDir, newDir)
                self.logger.debug(f"文件夹已成功重命名为: {newDir}")
            except OSError as e:
                self.logger.warning(f"重命名文件夹时出错: {e}")
                self.copyDirectory(oldDir, newDir)
        else:
            self.logger.debug(f"源文件夹不存在: {oldDir}")
            os.makedirs(newDir, exist_ok=True)
            self.logger.debug(f"已创建新文件夹: {newDir}")

    def copyDirectory(self, src, dst):
        self.logger.info(f"复制目录{src} -> {dst}")
        if not os.path.exists(dst):
            os.makedirs(dst)
        for item in os.listdir(src):
            s = os.path.join(src, item)
            d = os.path.join(dst, item)
            if os.path.isdir(s):
                shutil.copytree(s, d, dirs_exist_ok=True)
            else:
                shutil.copy2(s, d)
        self.logger.debug(f"文件已成功复制到: {dst}")

    def handleExistingExam(self, value, imgsDir, dataDir):
        value1, ok1 = QInputDialog.getText(self, "是否录入", "此为已存在手法,是否重新录入!:", QLineEdit.Normal, value)
        if ok1:
            dialog1 = InputDialog()
            if dialog1.exec_():
                value1 = dialog1.get_input()
                if not value1:
                    value1="未添加"
                if value1:
                    self.label_Info.setText(value)
                    self.filePathImgDir = imgsDir
                    self.filePath = os.path.join(dataDir, "{}.csv".format(value))
                    self.logger.debug("文件路径：{}".format(self.filePath))
                    self.inputflag = 1
                    self.exam_type.refresh_exam(value)
                    self.exam_type.define_exam([value], [value1])

    def saveExamData(self, value, actual_duration):
        if self.repeat > 1:
            self.list1 = self.list1 * self.repeat
            self.list2 = self.list2 * self.repeat

        create_csv_file(self.filePath, self.list1, self.list2)
        self.begin_exam = 0
        self.exam_type.insert_time(value, actual_duration)
        ShareInfo.logger.info('科目名称：{} 时长：{}'.format(value, actual_duration))

    def updateUIAfterStop(self):
        self.btn_camerastart.setText(u'开启摄像头')
        for btn in [self.btn_menu0, self.btn_menu1, self.btn_menu2, self.btn_menu3,
                    self.btn_menu4, self.btn_menu5, self.btn_camerastart, self.btn_inputstart,
                    self.exam_Box_2, self.btn_inputexchange, self.btn_inputInfo,
                    self.btn_inputRepeat, self.btn_examdelete, self.btn_colorpick_2]:
            btn.setEnabled(True)
        self.btn_inputstop.setEnabled(False)
        self.thread_start = 0
        self.reboot(1)

    # 以上NewStop函数直到这里，都是“录入结束”按钮点击后的处理内容

    def get_camera_id(self):
        # 先清空列表，因为每次都是append()
        self.list_id.clear()
        cameras = list_video_devices()
        self.logger.debug(f"检测到所有摄像头：{cameras}")
        # [(0, 'Integrated Webcam'), (1, '2K USB Camera'), (2, '2K USB Camera')]
        for i in range(len(cameras)):
            #找出名称为 "2K USB Camera" 的摄像头4M HD Camera  2K USB Camera
            #如果更改了摄像头型号，需要修改这里
            if cameras[i][1] == "4M HD Camera":
                self.list_id.append(i)
                ShareInfo.logger.info('摄像头信息：{}'.format(cameras[i]))

    def cam_exchange(self):
        self.logger.info("尝试切换摄像头")
        if len(self.list_id) != 2:  # 是否已经获取过两个摄像头id，有过的话就不需要再获取
            self.get_camera_id()
        if len(self.list_id) == 2:
            # 先关闭摄像头，再切换摄像头
            self.cam_stop()
            temp = self.list_id[0]
            self.list_id[0] = self.list_id[1]
            self.list_id[1] = temp
            QMessageBox.information(self, '提示', '成功切换摄像头,请点击开启摄像头进行查看!',
                                    QMessageBox.Yes | QMessageBox.No,
                                    QMessageBox.Yes)
            # 修改flag
            file_path = 'flag.txt'
            # 打开文件并读取内容
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
                flag = int(content)
            self.logger.debug("切换前，falg=" + str(flag))
            # 进行异或运算
            flag ^= 1
            # 将新的flag值转换回字符串
            self.logger.debug("切换结束,flag=" + str(flag) + "")
            new_content = str(flag)
            # 将新的内容写回文件
            with open(file_path, 'w', encoding='utf-8') as file:
                file.write(new_content)

        else:
            QMessageBox.information(self, '警告', '请先连接好摄像头!', QMessageBox.Yes | QMessageBox.No,
                                    QMessageBox.Yes)
            self.logger.error("摄像头未连接")
    # 训练模式-宽
    def SpinBoxWidthChanged(self):
        ShareInfo.logger.info('电子围栏宽：{}'.format(self.spinBox_width.value()))

    # 训练模式-高
    def SpinBoxHeightChanged(self):
        ShareInfo.logger.info('电子围栏高：{}'.format(self.spinBox_height.value()))

    def examTotrain(self):
        # 进入训练模式
        self.stackedWidget.setCurrentIndex(5)
        self.mode = 1
        ShareInfo.logger.info('进入训练（围栏）模式')

    def trainToexam(self):
        self.stackedWidget.setCurrentIndex(2)
        self.mode = 0
        ShareInfo.logger.info('进入考试模式')

    # 考试和训练
    # 用于初始化和启动摄像头
    def cam_start(self):
        self.logger.info("启动摄像头进行考试/训练")
        if len(self.list_id) != 2:  # 是否已经获取过两个摄像头id，有过的话就不需要再获取
            self.get_camera_id()
        if len(self.list_id) == 2:
            # 两个摄像头的id号
            self.id1 = self.list_id[0]
            self.id2 = self.list_id[1]
            # 存轨迹的表清空，因为是append()
            self.list1.clear()
            self.list2.clear()
            if self.InputorExam == 2:  # 考试中心
                if self.mode== 0:  # 考试
                    # 下面两个组件是右下角的两个多行文本，用来显示考试/训练状态
                    self.edit_trace1.clear()
                    self.edit_trace2.clear()

                    # ************改（徐）
                    if self.thread1 is None:
                        self.thread1 = WebcamStream1(self, self.label_show, self.id1)
                        self.thread2 = WebcamStream2(self, self.label_show1, self.id2)
                    else:
                        ShareInfo.logger.info("我是旧线程")
                        self.thread1.init_again(self.label_show, self.id1)
                        self.thread2.init_again(self.label_show1, self.id2)
                    try:
                        self.thread1.start()
                        self.thread2.start()
                        self.thread_start = 1
                        self.media.text = "摄像头已开启！请选择艾灸条颜色！"
                        self.media.start()
                        # self.btn_camera_flag = 0

                        self.edit_trace1.appendPlainText("摄像头已成功开启!")
                        self.edit_trace2.appendPlainText("摄像头已成功开启!")
                        self.thread1.getArea1.connect(self.show_area1)
                        self.thread2.getArea2.connect(self.show_area2)
                        self.thread1.getInfo1.connect(self.display1)
                        self.thread2.getInfo2.connect(self.display2)
                        self.logger.info("考试模式摄像头启动成功")
                        self.logger.info('getArea连接成功')
                        self.btn_examstart.setEnabled(True)
                        self.btn_cam_start.setText(u"摄像头已开启")
                        self.btn_cam_start.setEnabled(False)
                        self.btn_video1.setEnabled(False)
                        self.btn_stopExam.setEnabled(True)
                        self.btn_examStudy.setEnabled(False)  # 前往训练模式
                    except Exception as e:
                        self.logger.error(f"考试模式启动摄像头失败：{e}")
                elif self.mode == 1:  # 围栏模式
                    self.edit_trace1_3.clear()
                    self.edit_trace2_3.clear()
                    # 异常判断，宽高选择框如果未输入值
                    if self.spinBox_width.value() == 0:
                        width_h = 100  # 水平
                    else:
                        width_h = self.spinBox_width.  value()
                    if self.spinBox_width_2.value() == 0:
                        width_v = 100  # 垂直
                    else:
                        width_v = self.spinBox_width_2.value()
                    if self.spinBox_height.value() == 0:
                        height_h = 100
                    else:
                        height_h = self.spinBox_height.value()
                    if self.spinBox_height_2.value() == 0:
                        height_v = 100
                    else:
                        height_v = self.spinBox_height_2.value()
                    ShareInfo.logger.info('水平电子围栏宽:{} 高:{}'.format(width_h, height_h))
                    ShareInfo.logger.info('垂直电子围栏宽:{} 高:{}'.format(width_v, height_v))

                    # *************改（徐）
                    if self.thread1_train is None:
                        self.thread1_train = WebcamStreamTrain1(self, self.label_show_3, self.id1, width_h, height_h)
                        self.thread2_train = WebcamStreamTrain2(self, self.label_show1_3, self.id2, width_v, height_v)
                    else:
                        ShareInfo.logger.info("我是旧线程")
                        self.thread1_train.init_again(self.label_show_3, self.id1, width_h, height_h)
                        self.thread2_train.init_again(self.label_show1_3, self.id2, width_v, height_v)

                    try:
                        self.thread1_train.start()
                        self.thread2_train.start()
                        self.thread_start = 1
                        self.media.text = "摄像头已开启！请选择艾灸条颜色！"
                        self.media.start()
                    except Exception as e:
                        ShareInfo.logger.info('摄像头未正常开启！')
                        ShareInfo.logger.warning(e)

                    # self.btn_camera_flag = 0

                    self.edit_trace1_3.appendPlainText("摄像头已成功开启!")
                    self.edit_trace2_3.appendPlainText("摄像头已成功开启!")
                    self.thread1_train.getArea1.connect(self.show_area1)
                    self.thread2_train.getArea2.connect(self.show_area2)
                    print('getArea连接成功')
                    self.thread1_train.getInfo1.connect(self.display1)
                    self.thread2_train.getInfo2.connect(self.display2)

                    self.btn_trainstart.setEnabled(True)
                    self.btn_cam_start_2.setText(u"摄像头已开启")
                    self.btn_cam_start_2.setEnabled(False)
                    self.btn_stopTrain.setEnabled(True)
                    self.btn_backExam.setEnabled(False)  # 返回考试模式btn

                    # self.thread1_train.getRegion.connect(self.isRegion1)
                    # self.thread2_train.getRegion.connect(self.isRegion2)
            else:  # 训练中心
                self.edit_trace1_5.clear()
                self.edit_trace2_5.clear()
                # 异常判断，宽高选择框如果未输入值
                if self.spinBox_width_3.value() == 0:
                    width_h = 100  # 水平
                else:
                    width_h = self.spinBox_width_3.value()
                if self.spinBox_width_4.value() == 0:
                    width_v = 100  # 垂直
                else:
                    width_v = self.spinBox_width_4.value()
                if self.spinBox_height_3.value() == 0:
                    height_h = 100
                else:
                    height_h = self.spinBox_height_3.value()
                if self.spinBox_height_4.value() == 0:
                    height_v = 100
                else:
                    height_v = self.spinBox_height_4.value()
                ShareInfo.logger.info('水平电子围栏宽:{} 高:{}'.format(width_h, height_h))
                ShareInfo.logger.info('垂直电子围栏宽:{} 高:{}'.format(width_v, height_v))
                # 摄像头线程创建/重启
                if self.thread1_train is None:
                    self.thread1_train = WebcamStreamTrain1(self, self.label_show_5, self.id1, width_h, height_h)
                    self.thread2_train = WebcamStreamTrain2(self, self.label_show1_5, self.id2, width_v, height_v)
                else:
                    ShareInfo.logger.info("我是旧线程")
                    self.thread1_train.init_again(self.label_show_5, self.id1, width_h, height_h)
                    self.thread2_train.init_again(self.label_show1_5, self.id2, width_v, height_v)
                try:
                    self.thread1_train.start()
                    self.thread2_train.start()
                    self.thread_start = 1
                    self.media.text = "摄像头已开启！请选择艾灸条颜色！"
                    self.media.start()
                except Exception as e:
                    ShareInfo.logger.error(f'摄像头未正常开启:{e}')
                #
                self.edit_trace1_5.appendPlainText("摄像头已成功开启!")
                self.edit_trace2_5.appendPlainText("摄像头已成功开启!")
                self.thread1_train.getArea1.connect(self.show_area1)
                self.thread2_train.getArea2.connect(self.show_area2)
                self.thread1_train.getInfo1.connect(self.display1)
                self.thread2_train.getInfo2.connect(self.display2)
                self.logger.info('getarea连接成功')
                #  一些按钮能否点击
                self.btn_trainstart_2.setEnabled(True)
                self.btn_cam_start_3.setText(u"摄像头已开启")
                self.btn_cam_start_3.setEnabled(False)
                self.btn_stopTrain_2.setEnabled(True)
                # 判断是否超出电子围栏
                self.thread1_train.getRegion.connect(self.isRegion1)
                self.thread2_train.getRegion.connect(self.isRegion2)

            # 上方菜单栏不可点击
            self.btn_menu0.setEnabled(False)
            self.btn_menu1.setEnabled(False)
            self.btn_menu2.setEnabled(False)
            self.btn_menu3.setEnabled(False)
            self.btn_menu4.setEnabled(False)
            self.btn_menu5.setEnabled(False)

        else:
            QMessageBox.information(self, '警告', '请检查摄像头是否与电脑成功连接!', QMessageBox.Yes | QMessageBox.No,
                                    QMessageBox.Yes)
            self.logger.error("摄像头数量不足，无法启动")

    # 重启程序，不同的num会跳转到不同的界面
    def reboot(self, num):
        self.logger.info(f"重启程序，目标页面：{num}")
        # 停止摄像头
        self.cam_stop()
        path = './main.exe'
        username = ShareInfo.main.uname
        password = ShareInfo.main.password
        try:
            # 构建程序的命令行参数
            path_with_args = f"{path} {username} {password} {num}"
            # 用于启动一个新的程序实例，并且确保新进程不会继承当前进程的文件描述符
            subprocess.Popen(path_with_args, close_fds=True)
            QMessageBox.warning(self, '提示', '正在重启程序', QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            time.sleep(4)
            ShareInfo.logger.info('开启程序成功!')
            # os._exit(0) 被用于立即退出程序，这将终止当前进程及其所有线程
            os._exit(0)
        except Exception as e:
            # logger.exception('开启程序失败!')
            ShareInfo.logger.error(f'开启程序失败:{e}')

    # 考试和训练-结束考试
    def cam_stop(self):
        # thread_start摄像头是否开启，没开的话就不必关
        # 重新启用输入
        #InputExam:1：科目录入 2：考试中心 3：训练中心
        self.enable_all_inputs()
        if self.thread_start:
            if self.InputorExam == 1:
                self.thread1.btn_save_flag = 0
                self.thread2.btn_save_flag = 0
                self.thread1.is_collecting = False
                self.thread2.is_collecting = False

                # 重置
                try:
                    # 关闭槽函数连接，保证该函数至下次开始考试不再触发
                    self.thread1.getArea1.disconnect(self.show_area1)
                    self.thread2.getArea2.disconnect(self.show_area2)
                    self.thread1.getInfo1.disconnect(self.display1)
                    self.thread2.getInfo2.disconnect(self.display2)
                    self.shortcut_toggle.deleteLater()
                    self.shortcut_toggle = None
                except Exception as e:
                    pass

                # self.thread2.timeCount.disconnect(self.display_time)
            elif self.InputorExam == 2:
                if self.mode == 0:
                    self.thread1.btn_save_flag = 0
                    self.thread2.btn_save_flag = 0
                    self.thread1.is_collecting = False
                    self.thread2.is_collecting = False
                    # 重置
                    try:
                        self.thread1.getArea1.disconnect(self.show_area1)
                        self.thread2.getArea2.disconnect(self.show_area2)
                        self.thread1.getInfo1.disconnect(self.display1)
                        self.thread2.getInfo2.disconnect(self.display2)
                        self.shortcut_toggle.deleteLater()
                        self.shortcut_toggle = None
                        if self.begin_exam == 1:
                            self.thread2.timeCount.disconnect(self.display_time)
                    except Exception as e:
                        pass
                else:
                    self.thread1_train.btn_save_flag = 0
                    self.thread2_train.btn_save_flag = 0
                    self.thread1_train.is_collecting = False
                    self.thread2_train.is_collecting = False
                    # 重置
                    try:
                        self.thread1_train.getArea1.disconnect(self.show_area1)
                        self.thread2_train.getArea2.disconnect(self.show_area2)
                        self.thread1_train.getInfo1.disconnect(self.display1)
                        self.thread2_train.getInfo2.disconnect(self.display2)
                        self.shortcut_toggle.deleteLater()
                        self.shortcut_toggle = None
                        if self.begin_exam == 1:
                            self.thread2_train.timeCount.disconnect(self.display_time)
                    except Exception as e:
                        pass
            else:
                # self.thread1_train.btn_save_flag = 0
                # self.thread2_train.btn_save_flag = 0
                self.thread1_train.is_collecting = False
                self.thread2_train.is_collecting = False

                # 重置
                try:
                    self.thread1_train.getArea1.disconnect(self.show_area1)
                    self.thread2_train.getArea2.disconnect(self.show_area2)
                    self.thread1_train.getInfo1.disconnect(self.display1)
                    self.thread2_train.getInfo2.disconnect(self.display2)
                    self.thread1_train.getRegion.disconnect(self.isRegion1)
                    self.thread2_train.getRegion.disconnect(self.isRegion2)
                    self.shortcut_toggle.deleteLater()
                    self.shortcut_toggle = None
                    if self.begin_exam == 1:
                        self.thread2_train.timeCount.disconnect(self.display_time)
                except Exception as e:
                    pass

            # self.btn_camera_flag = 1
            # 是否开始考试/训练
            if self.begin_exam:
                if self.InputorExam == 2:
                    if self.mode == 0:
                        create_csv_file(self.filePath_test, self.list1, self.list2)
                        self.label_show.clear()
                        self.label_show1.clear()
                        self.btn_cam_start.setText(u'开启摄像头')
                        self.btn_cam_start.setEnabled(True)
                        self.btn_video1.setEnabled(True)
                        self.btn_stopExam.setEnabled(False)
                        self.btn_colorpick.setEnabled(True)
                        self.btn_examstart.setEnabled(True)
                        self.btn_examStudy.setEnabled(True)  # 前往训练模式
                        self.progress_bar.setValue(0)  # 进度条归零
                        # # 关闭槽函数连接
                        # self.thread2.timeCount.disconnect(self.display_time)

                    else:
                        create_csv_file(self.filePath_test, self.list1, self.list2)
                        self.label_show_3.clear()
                        self.label_show1_3.clear()
                        self.btn_cam_start_2.setText(u'开启摄像头')
                        self.btn_cam_start_2.setEnabled(True)
                        self.btn_stopTrain.setEnabled(False)
                        self.btn_colorpick_3.setEnabled(True)
                        self.btn_trainstart.setEnabled(True)
                        self.btn_backExam.setEnabled(True)  # 返回考试模式
                        self.progress_bar_2.setValue(0)  # 进度条归零
                        # # 关闭槽函数连接
                        # self.thread2_train.timeCount.disconnect(self.display_time)
                elif self.InputorExam == 3:
                    # 训练中心不需要保存轨迹
                    # create_csv_file(self.filePath_test, self.list1, self.list2)
                    self.label_show_5.clear()
                    self.label_show1_5.clear()
                    self.btn_cam_start_3.setText(u'开启摄像头')
                    self.btn_cam_start_3.setEnabled(True)
                    self.btn_stopTrain_2.setEnabled(False)
                    self.btn_trainstart_2.setEnabled(True)
                    self.btn_colorpick_4.setEnabled(True)
                    self.progress_bar_3.setValue(0)  # 进度条归零

                self.begin_exam = 0
                self.media.text = "考试结束！"
                self.media.start()
            else:
                if self.InputorExam == 2:
                    if self.mode == 0:
                        self.label_show.clear()
                        self.label_show1.clear()
                        self.btn_cam_start.setText(u'开启摄像头')
                        self.btn_cam_start.setEnabled(True)
                        self.btn_video1.setEnabled(True)
                        self.btn_stopExam.setEnabled(False)
                        self.btn_colorpick.setEnabled(True)
                        self.btn_examstart.setEnabled(True)
                        self.btn_examStudy.setEnabled(True)  # 前往训练模式
                        self.media.text = "未开始考试"
                        self.media.start()
                    else:
                        self.label_show_3.clear()
                        self.label_show1_3.clear()
                        self.btn_cam_start_2.setText(u'开启摄像头')
                        self.btn_cam_start_2.setEnabled(True)
                        self.btn_stopTrain.setEnabled(False)
                        self.btn_colorpick_3.setEnabled(True)
                        self.btn_trainstart.setEnabled(True)
                        self.btn_backExam.setEnabled(True)  # 返回考试模式
                        self.media.text = "未开始练习"
                        self.media.start()
                elif self.InputorExam == 3:
                    self.label_show_5.clear()
                    self.label_show1_5.clear()
                    self.btn_cam_start_3.setText(u'开启摄像头')
                    self.btn_cam_start_3.setEnabled(True)
                    self.btn_stopTrain_2.setEnabled(False)
                    self.btn_trainstart_2.setEnabled(True)
                    self.btn_colorpick_4.setEnabled(True)
                    self.media.text = "未开始练习"
                    self.media.start()

            if self.timer.isActive():
                self.timer.stop()
            self.color_pick = 0

            if self.InputorExam == 2:
                if self.mode == 0:
                    self.thread1.stop()
                    time.sleep(0.5)
                    self.thread2.stop()
                    time.sleep(0.5)
                    self.thread1.cap.release()  # 关闭画面
                    self.thread2.cap.release()
                    ShareInfo.logger.info('成功释放摄像头资源')
                    ShareInfo.logger.info("视频1线程run()完成{}".format(self.thread1.isFinished()))
                    ShareInfo.logger.info("视频2线程run()完成{}".format(self.thread2.isFinished()))

                    self.thread1.camera_label.setPixmap(QPixmap(""))  # 清空画面
                    self.thread2.camera_label.setPixmap(QPixmap(""))
                else:
                    self.thread1_train.stop()
                    time.sleep(0.5)
                    self.thread2_train.stop()
                    time.sleep(0.5)
                    self.thread1_train.cap.release()  # 关闭画面
                    self.thread2_train.cap.release()
                    ShareInfo.logger.info("视频1线程run()完成{}".format(self.thread1_train.isFinished()))
                    ShareInfo.logger.info("视频2线程run()完成{}".format(self.thread2_train.isFinished()))

                    self.thread1_train.camera_label.setPixmap(QPixmap(""))  # 清空画面
                    self.thread2_train.camera_label.setPixmap(QPixmap(""))
            elif self.InputorExam == 3:
                self.thread1_train.stop()
                time.sleep(0.5)
                self.thread2_train.stop()
                time.sleep(0.5)
                self.thread1_train.cap.release()  # 关闭画面
                self.thread2_train.cap.release()
                ShareInfo.logger.info("视频1线程run()完成{}".format(self.thread1_train.isFinished()))
                ShareInfo.logger.info("视频2线程run()完成{}".format(self.thread2_train.isFinished()))

                self.thread1_train.camera_label.setPixmap(QPixmap(""))  # 清空画面
                self.thread2_train.camera_label.setPixmap(QPixmap(""))

            global color_limit1
            color_limit1 = []
            global color_limit2
            color_limit2 = []

            self.btn_menu0.setEnabled(True)
            self.btn_menu2.setEnabled(True)
            self.btn_menu3.setEnabled(True)
            self.btn_menu4.setEnabled(True)
            self.btn_menu1.setEnabled(True)
            self.btn_menu5.setEnabled(True)
            self.thread_start = 0

    # 录入、考试、训练用该校验方法
    # 确保了在开始正式考试或录入前，所有必要的准备工作都已完成
    def exam_start_init(self):
        # 确保摄像头已经开启且颜色选择完成
        if self.color_pick == 3 and self.thread_start:

            # 语音提示
            self.media.text = "开始校验！"
            self.media.start()

            # 根据当前的考试或录入模式，执行不同的逻辑
            if self.InputorExam == 1:  # 科目录入
                # 标记科目录入线程开始考试
                self.thread2.begin_exam = 1
                # 禁用科目录入开始按钮，防止重复点击
                self.btn_inputstart.setEnabled(False)
            elif self.InputorExam == 2:  # 考试中心
                # 根据当前模式（考试或训练），执行不同逻辑
                if self.mode == 0:
                    self.thread2.begin_exam = 1
                    self.btn_examstart.setEnabled(False)  # 开始校验按钮不允许按
                else:
                    self.thread2_train.begin_exam = 1
                    self.btn_trainstart.setEnabled(False)
            else:  # 训练中心
                self.thread2_train.begin_exam = 1
                self.btn_trainstart_2.setEnabled(False)

            self.color_pick = 0

    # 考试和训练-正式开始考
    def exam_start(self):
        #list1、list2是摄像头1
        self.list1.clear()
        self.list2.clear()
        self.begin_exam = 1
        if self.InputorExam == 2:
            if self.mode == 0:  # 考试模式
                self.disable_all_inputs()
                self.thread1.btn_save_flag = 1
                self.thread2.btn_save_flag = 1
                # 暂停
                self.thread1.is_collecting = True
                self.thread2.is_collecting = True
                # 绑定空格实现暂停
                self.shortcut_toggle = QShortcut(QKeySequence("Space"), self)
                self.shortcut_toggle.activated.connect(self.thread1.toggle_pause)
                self.shortcut_toggle.activated.connect(self.thread2.toggle_pause)
                # 记录开始时间，用于后续计算时长
                self.thread1.start_time = cv2.getTickCount()
                self.thread2.start_time = cv2.getTickCount()
                # 连接信号，用于更新考试时间显示
                self.thread2.timeCount.connect(self.display_time)
            else:  # 训练（围栏）模式
                self.disable_all_inputs()
                self.thread1_train.btn_save_flag = 1
                self.thread2_train.btn_save_flag = 1

                self.thread1_train.is_collecting = True
                self.thread2_train.is_collecting = True
                # 绑定空格实现暂停
                self.shortcut_toggle = QShortcut(QKeySequence("Space"), self)
                self.shortcut_toggle.activated.connect(self.thread1_train.toggle_pause)
                self.shortcut_toggle.activated.connect(self.thread2_train.toggle_pause)
                self.thread1_train.start_time = cv2.getTickCount()
                self.thread2_train.start_time = cv2.getTickCount()
                self.thread2_train.timeCount.connect(self.display_time)
        elif self.InputorExam == 3:
            # 不需要记录视频
            # self.thread1_train.btn_save_flag = 1
            # self.thread2_train.btn_save_flag = 1
            self.disable_all_inputs()
            self.thread1_train.is_collecting = True
            self.thread2_train.is_collecting = True
            self.shortcut_toggle = QShortcut(QKeySequence("Space"), self)
            # 设置快捷键的上下文为应用程序级别
            self.shortcut_toggle.setContext(Qt.ApplicationShortcut)
            self.shortcut_toggle.activated.connect(self.thread1_train.toggle_pause)
            self.shortcut_toggle.activated.connect(self.thread2_train.toggle_pause)
            self.thread1_train.start_time = cv2.getTickCount()
            self.thread2_train.start_time = cv2.getTickCount()
            self.thread2_train.timeCount.connect(self.display_time)

    def isRegion(self, num1, num2):
        inRegion = num1 + num2
        # 总共有30帧，训练中心才需要语音
        if self.InputorExam == 3:
            if inRegion < 30:
                self.media.text = "超出区域！"
                self.media.start()
            # elif inRegion > 30:
            #     self.media.text = "未检测到目标！"
            #     self.media.start()

    def isRegion1(self, num):
        self.num1 = num

    def isRegion2(self, num):
        self.num2 = num
        self.isRegion(self.num1, self.num2)

    def display_time(self, strr):
        pageNum = 0
        if self.begin_exam == 1:
            # **************高6.7
            self.totaltime = self.exam_type.gettime(self.exam_text)
            progress = int((float(strr) / float(self.totaltime)) * 100)
            # 考试进度条
            if self.InputorExam == 2:
                if self.mode == 0:
                    self.progress_bar.setValue(progress)  # 考试中心
                    pageNum = 2
                else:
                    self.progress_bar_2.setValue(progress)  # 考试中心-训练（围栏）模式
                    pageNum = 5
            elif self.InputorExam == 3:
                self.progress_bar_3.setValue(progress)  # 训练中心
                pageNum = 6

                # **************高6.7
            if float(strr) >= float(self.totaltime):
                # 关闭槽函数连接，保证该函数至下次开始考试不再触发
                # if self.InputorExam == 2:
                #     if self.mode == 0:
                #         self.thread1.getArea1.disconnect(self.show_area1)
                #         self.thread2.getArea2.disconnect(self.show_area2)
                #         self.thread1.getInfo1.disconnect(self.display1)
                #         self.thread2.getInfo2.disconnect(self.display2)
                #         self.thread2.timeCount.disconnect(self.display_time)
                #     else:
                #         self.thread1_train.getArea1.disconnect(self.show_area1)
                #         self.thread2_train.getArea2.disconnect(self.show_area2)
                #         self.thread1_train.getInfo1.disconnect(self.display1)
                #         self.thread2_train.getInfo2.disconnect(self.display2)
                #         self.thread2_train.timeCount.disconnect(self.display_time)
                # elif self.InputorExam == 3:
                #     self.thread1_train.getArea1.disconnect(self.show_area1)
                #     self.thread2_train.getArea2.disconnect(self.show_area2)
                #     self.thread1_train.getInfo1.disconnect(self.display1)
                #     self.thread2_train.getInfo2.disconnect(self.display2)
                #     self.thread2_train.timeCount.disconnect(self.display_time)
                self.reboot(pageNum)

    # 界面右下侧：水平摄像头状态展示
    def display1(self, content):
        if self.InputorExam == 1:
            self.edit_trace2_2.appendPlainText(content)
        elif self.InputorExam == 2:
            if self.mode == 0:
                self.edit_trace1.appendPlainText(content)
            else:
                self.edit_trace2_3.appendPlainText(content)
        else:
            self.edit_trace2_5.appendPlainText(content)

    # 界面右下侧：垂直摄像头状态展示
    # 通过这个函数启动轨迹记录和视频存储
    # 罗，新增需求，更换顺序
    def display2(self, content):
        if self.InputorExam == 1:  # 录入
            self.edit_trace1_2.appendPlainText(content)
            if content == "开始考试！":
                # *************改（徐）
                video_fourcc = cv2.VideoWriter_fourcc(*"mp4v")  # VideoWriter_fourcc为视频编解码器
                # 开始采集，允许空格键控制暂停
                self.thread1.is_collecting = True
                self.thread2.is_collecting = True
                # 水平视频帧写入
                self.thread1.video_writer = cv2.VideoWriter(
                    r'{}.avi'.format(os.path.join(os.path.join('imgs', self.uname, 'tmp', '标准'), '水平')),
                    video_fourcc, 30, (1280, 720))
                # 垂直视频帧写入
                self.thread2.video_writer = cv2.VideoWriter(
                    r'{}.avi'.format(os.path.join(os.path.join('imgs', self.uname, 'tmp', '标准'), '垂直')),
                    video_fourcc, 30, (1280, 720))

                self.media.text = "已完成校验,开始录入"

                self.media.start()
                time.sleep(3)
                self.media.text="等待结束"

                # 科目录入启动轨迹记录和视频存储
                self.newInput()

        elif self.InputorExam == 2:  # 考试和训练
            if self.mode == 0:  # 考试
                self.edit_trace2.appendPlainText(content)
            else:  # 训练
                self.edit_trace1_3.appendPlainText(content)

            if content == "开始考试！":
                # **************改（徐）
                # 时间戳，涉及到存储文件（字符串型）
                time_stamp = time.strftime("%Y-%m-%d %H-%M-%S", time.localtime())
                if self.mode == 0:  # 考试
                    self.exam_text = self.exam_Box.currentText()  # 获取考试科目
                    self.filePath = os.path.join('test_data/admin', self.exam_text, '标准',
                                                 '{}.csv'.format(self.exam_text))  # 标准轨迹路径
                    dataDir = os.path.join('test_data', self.uname, self.exam_text, '考试', time_stamp)  # 考试轨迹所在文件夹
                    self.filePath_test = os.path.join(dataDir, '{}.csv'.format(self.exam_text))  # 考试轨迹完整路径
                    self.filePath_testImgDir = os.path.join('imgs', self.uname, self.exam_text, '考试',
                                                            time_stamp)  # 考试视频存储文件夹
                    # 创建必需的文件夹
                    if os.path.exists(dataDir):
                        shutil.rmtree(dataDir)
                    if os.path.exists(self.filePath_testImgDir):
                        shutil.rmtree(self.filePath_testImgDir)
                    os.makedirs(dataDir)
                    os.makedirs(self.filePath_testImgDir)
                    # 视频存储器
                    video_fourcc = cv2.VideoWriter_fourcc(*"mp4v")

                    self.thread1.video_writer = cv2.VideoWriter(
                        r'{}.avi'.format(os.path.join(self.filePath_testImgDir, '水平')),
                        video_fourcc, 30, (1280, 720))
                    self.thread2.video_writer = cv2.VideoWriter(
                        r'{}.avi'.format(os.path.join(self.filePath_testImgDir, '垂直')),
                        video_fourcc, 30, (1280, 720))

                else:  # 训练（围栏）
                    self.exam_text = self.exam_Box_5.currentText()
                    self.filePath = os.path.join('test_data/admin', self.exam_text, '标准',
                                                 '{}.csv'.format(self.exam_text))
                    dataDir = os.path.join('test_data', self.uname, self.exam_text, '围栏考试', time_stamp)
                    self.filePath_test = os.path.join(dataDir, '{}.csv'.format(self.exam_text))
                    self.filePath_testImgDir = os.path.join('imgs', self.uname, self.exam_text, '围栏考试', time_stamp)
                    if os.path.exists(dataDir):
                        shutil.rmtree(dataDir)
                    if os.path.exists(self.filePath_testImgDir):
                        shutil.rmtree(self.filePath_testImgDir)
                    os.makedirs(dataDir)
                    os.makedirs(self.filePath_testImgDir)

                    video_fourcc = cv2.VideoWriter_fourcc(*"mp4v")
                    self.thread1_train.video_writer = cv2.VideoWriter(
                        r'{}.avi'.format(os.path.join(self.filePath_testImgDir, '水平')),
                        video_fourcc, 30, (1280, 720))
                    self.thread2_train.video_writer = cv2.VideoWriter(
                        r'{}.avi'.format(os.path.join(self.filePath_testImgDir, '垂直')),
                        video_fourcc, 30, (1280, 720))
                # 存储考试时长
                self.totaltime = self.exam_type.gettime(self.exam_text)
                self.media.text = "考试时长为{}秒,请开始考试".format(int(self.totaltime))
                self.media.start()
                time.sleep(5)
                # 考试和训练启动轨迹记录和视频存储
                self.exam_start()
        else:  # 训练中心，仅仅是语音播报，不需要记录轨迹和视频
            self.edit_trace1_5.appendPlainText(content)
            if content == '开始考试！':
                # time_stamp = time.strftime("%Y-%m-%d %H-%M-%S", time.localtime())
                self.exam_text = self.exam_Box_6.currentText()
                # print("考试科目：{}".format(self.exam_text))


                self.filePath = os.path.join('test_data/admin', self.exam_text, '标准',
                                             '{}.csv'.format(self.exam_text))
                # dataDir = os.path.join('test_data', self.uname, self.exam_text, '训练', time_stamp)
                # self.filePath_test = os.path.join(dataDir, '{}.csv'.format(self.exam_text))
                # self.filePath_testImgDir = os.path.join('imgs', self.uname, self.exam_text, '训练', time_stamp)
                # if os.path.exists(dataDir):
                #     shutil.rmtree(dataDir)
                # if os.path.exists(self.filePath_testImgDir):
                #     shutil.rmtree(self.filePath_testImgDir)
                # os.makedirs(dataDir)
                # os.makedirs(self.filePath_testImgDir)
                #
                # video_fourcc = cv2.VideoWriter_fourcc(*"mp4v")
                # self.thread1_train.video_writer = cv2.VideoWriter(
                #     r'{}.avi'.format(os.path.join(self.filePath_testImgDir, '水平')),
                #     video_fourcc, 30, (1280, 720))
                # self.thread2_train.video_writer = cv2.VideoWriter(
                #     r'{}.avi'.format(os.path.join(self.filePath_testImgDir, '垂直')),
                #     video_fourcc, 30, (1280, 720))

                self.totaltime = self.exam_type.gettime(self.exam_text)
                self.media.text = "考试时长为{}秒,请开始考试".format(int(self.totaltime))
                self.media.start()
                time.sleep(5)
                # 启动轨迹记录和视频存储
                self.exam_start()

    def show_area1(self, object):
        # 获取得到该帧的maxArea
        self.list1.append(object)
        # list1[1]1234 list[2]1234  list[3] list[4]

    def show_area2(self, object):
        self.list2.append(object)

    def onTextChanged(self, text):
        if text.isdigit():
            pass
        else:
            QMessageBox.information(self, '警告', '请输入数字',
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)

    def onTextChanged2(self, text):
        if text.isdigit():
            if 1 <= int(text) <= 10:
                pass
            else:
                QMessageBox.information(self, '警告', '请输入数字1-10',
                                        QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
        else:
            QMessageBox.information(self, '警告', '请输入数字',
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)

    # 判断是否为数字
    def is_number(self, a):
        try:
            float(a)
            return True
        except ValueError:
            pass
        return False

    def getTrace(self):

        self.logger.info("开始计算考试成绩")

        if len(self.lineEdit1.text()) == 0:
            cut_time = 1  # 默认去除1秒
        else:
            cut_time = int(self.lineEdit1.text())

        if len(self.lineEdit2.text()) == 0:
            piece_time = 1  # 默认按照1分钟分段
        else:
            piece_time = int(self.lineEdit2.text())

        if len(self.lineEdit3.text()) == 0:
            tolerance = 2  # 默认容许误差为2
        else:
            tolerance = int(self.lineEdit3.text())

        if len(self.lineEdit4.text()) == 0:
            distinction = 4  # 默认容许误差为8/2=4
        else:
            distinction = int(self.lineEdit4.text()) / 2

        # 贺·判断输入的难度系数是否合法
        if len(self.distance_Box.text()) == 0:
            self.DisFlag = 25
            self.distance_Box.setText(str(self.DisFlag))
        else:
            #     判断是否为数字
            if self.is_number(self.distance_Box.text()):
                #     判断是否在范围内
                if 1 <= float(self.distance_Box.text()) <= 100:
                    self.DisFlag = float(self.distance_Box.text())
                else:
                    QMessageBox.information(self, '警告', '难度系数请输入数字1-100',
                                            QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
                    return
            else:
                QMessageBox.information(self, '警告', '请正确输入数字',
                                        QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
                return

        self.edit_score.clear()
        # 创建评分线程
        scoreThread = getScore(self.filePath, self.filePath_test, cut_time, piece_time, tolerance,
                               distinction, relyHeight=self.DisFlag)
        # 禁用按钮
        self.btn_trace.setEnabled(False)
        # 语音播报
        scoreThread.score.connect(self.load_media)
        self.edit_score.appendPlainText("计算中,请稍等...")
        # 启动评分线程
        scoreThread.start()
        # 循环等待评分完成
        while (scoreThread.isFinished() == False):
            pass
        # 算分线程跑完后就quit线程
        scoreThread.quit()
        scoreThread.wait()
        del scoreThread

    def getTrace2(self):
        self.logger.info("开始计算围栏内时间占比")
        # 读取csv文件
        s1 = pd.read_csv(self.filePath).dropna()
        # 删除d1,d2列,实验不需要
        s1_np = np.array(s1.drop(columns=['d1', 'd2']))
        # dropna() 方法去除数据中的缺失值
        s2 = pd.read_csv(self.filePath_test).dropna()
        # 删除d1,d2列,实验不需要
        s2_np = np.array(s2.drop(columns=['d1', 'd2']))
        # 获取长度
        length = s1_np.__len__()
        length2 = s2_np.__len__()
        # 计算 s2_np 的长度（即艾灸条在围栏内的采样点数量）占 s1_np 长度（即总采样点数量）的比例
        grade = round(min(100, 100 * length2 / length), 2)
        self.edit_score.clear()
        self.edit_score.appendPlainText("考试过程中{}%的时间灸条在围栏内".format(grade))
        self.edit_score.appendPlainText("得分：{}分".format(grade))
        self.media.text = "得分" + str(float(grade))
        self.media.start()

    # getScore 方法中，最终评分的计算结果被存储在 self.score_list 列表中，并通过 self.score.emit(self.score_list) 发送出去
    def load_media(self, object):  # object 就是 self.score_list
        if object == 0:
            self.edit_score.appendPlainText("考核成绩不合格！得分为：" + str(object))
            self.media.text = "考核成绩不合格！得分为0"
            self.media.start()
            self.btn_trace.setEnabled(True)
            self.logger.info("考核成绩不合格！得分为0")
        else:

            lenscore = len(object)

            self.edit_score.clear()
            for i in range(lenscore):
                if i < 2:
                    self.edit_score.appendPlainText("水平-误差{}：".format(i + 1) + str((object[i])))
                elif i < 4:
                    self.edit_score.appendPlainText("垂直-误差{}：".format(i + 1) + str((object[i])))
                elif i == 4:
                    self.edit_score.appendPlainText("总误差：" + str((object[i])))
                elif i == 5:
                    self.edit_score.appendPlainText("得分：" + str(float(object[i])))

            self.media.text = "得分" + str(float(object[-1]))
            self.media.start()
            self.btn_trace.setEnabled(True)
            self.logger.info("得分：{}".format(float(object[-1])))

    # 控制本地视频的加载和播放
    def button_load_video_click(self):
        ShareInfo.logger.info("加载/关闭本地视频")
        if self.btn_video_flag == 1:  # 打开
            self.thread4 = video_stream(self, os.path.join('imgs', self.uname))
            self.btn_video_flag = 0
            self.btn_menu0.setEnabled(False)
            self.btn_menu2.setEnabled(False)
            self.btn_menu3.setEnabled(False)
            self.btn_menu4.setEnabled(False)
            self.btn_menu1.setEnabled(False)
            self.btn_menu5.setEnabled(False)
            self.btn_cam_start.setEnabled(False)
            # 将倍速按钮设为可以点击
            self.btn_speed.setEnabled(True)
            self.thread4.start()
            self.btn_video1.setText(u"关闭视频")
            self.logger.info("打开本地视频")

        else:  # 关闭
            # 强制终止线程
            self.thread4.terminate()
            # 为False的话，说明视频加载出了问题
            if self.thread4.stopped is False:
                self.thread4.stopped = True
                # 关闭视频 release
                self.thread4.cap.release()
            self.label_show.clear()
            self.btn_video1.setText(u'打开视频')
            self.btn_menu0.setEnabled(True)
            self.btn_menu2.setEnabled(True)
            self.btn_menu3.setEnabled(True)
            self.btn_menu4.setEnabled(True)
            self.btn_menu1.setEnabled(True)
            self.btn_menu5.setEnabled(True)
            self.btn_cam_start.setEnabled(True)
            self.btn_video_flag = 1
            self.logger.info("关闭本地视频")

    def btn_speed_click(self):
        if self.thread4.speed_flag == 1:
            # 设为已按下
            self.thread4.speed_flag = 2
            self.btn_speed.setText(u"x2倍")
            self.logger.info("设置视频倍速为2倍")

        elif self.thread4.speed_flag == 2:
            # 设为取消按下
            self.thread4.speed_flag = 3
            self.btn_speed.setText(u"x4倍")
            self.logger.info("设置视频倍速为4倍")

        else:
            self.thread4.speed_flag = 1
            self.btn_speed.setText(u"x1倍")
            self.logger.info("设置视频倍速为1倍")

    # 退出
    def onSignOut(self):
        # 首页视频暂停
        if self.player.state() == 1:
            self.player.pause()

        ShareInfo.main.hide()
        ShareInfo.login.show()
        ShareInfo.logger.info(f"{self.uname}退出登录")

    # 考试分析栏，“选择考试科目”
    # 弹出文件选择页面，用户选择考试轨迹表
    def chooseRecordByPath(self):
        # 允许点击按钮
        self.btn_show.setEnabled(True)

        if self.exam_text != '':  # 是否已经选择了科目（这个决定打开的窗口所在路径）
            # if self.InputorExam == 2:
            if self.mode == 0:
                # 返回值是一个元组，我们只需要第一个值就行
                csv_file, _ = QFileDialog.getOpenFileName(self, "Open",
                                                          os.path.join('test_data', self.uname, self.exam_text, '考试'),
                                                          "*.csv")
            else:
                csv_file, _ = QFileDialog.getOpenFileName(self, "Open",
                                                          os.path.join('test_data', self.uname, self.exam_text,
                                                                       '围栏考试'),
                                                          "*.csv")
        else:
            csv_file, _ = QFileDialog.getOpenFileName(self, "Open", os.path.join('test_data', self.uname, ''), "*.csv")

        if csv_file == '':
            QMessageBox.information(self, '警告', '选择不能为空，请重新选择!',
                                    QMessageBox.Yes, QMessageBox.Yes)
            ShareInfo.logger.warning("选择不能为空，请重新选择")
        else:
            # 考试/训练轨迹表完整路径
            self.filePath_test = csv_file
            # 获取科目名称
            category = re.search(r'.+/(.+)\.', csv_file).group(1)
            # 标准轨迹表完整路径
            self.filePath = os.path.join('test_data/admin', category, '标准', '{}.csv'.format(category))
            #桂：显示选择的文件名
            path_parts = []
            temp_path =csv_file
            # 循环拆分路径，直到无法再拆分为止
            while temp_path:
                temp_path, part = os.path.split(temp_path)
                if part=='':
                    break
                if part:  # 避免添加空字符串（处理根目录情况）
                    path_parts.append(part)
            # 反转列表，得到从根目录到文件名的顺序
            path_parts = path_parts[::-1]

            # 提取倒数前两个名称（注意：列表索引从0开始）
            if len(path_parts) >= 2:
                second_last = path_parts[-2]  # 倒数第二个
                last = path_parts[-1]  # 最后一个
                # print("倒数第二个名称：", second_last)  # 2025-06-24 14-59-30
                # print("最后一个名称：", last)  # 悬灸.csv
            self.chooseRecord.setText(f"{second_last}\n{last}")
            self.chooseRecord.setStyleSheet("font-size: 15px;")


    def wide_change(self):
        default_text = str(save_data.KNOWN_WIDTH)
        text, ok = QInputDialog.getText(self, '修改艾宽度',
                                        '请输入艾灸条宽度:', QLineEdit.Normal, default_text)
        if ok:
            # save_data.KNOWN_WIDTH=text
            # print(save_data.KNOWN_WIDTH)
            try:
                # 尝试将text转换为浮点数
                save_data.KNOWN_WIDTH = float(text)
                ShareInfo.logger.info(f"修改艾宽度为{save_data.KNOWN_WIDTH}")
            except ValueError:
                # 如果转换失败，提示用户输入的不是有效的数字
                QMessageBox.warning(self, '输入错误', '请输入有效的数字！')
                self.logger.error(f"无效的艾灸条宽度输入：{text}")

    # 禁用所有输入控件（包括QLineEdit, QPlainTextEdit, QTextEdit等）
    def disable_all_inputs(self,child=None):
        # 遍历当前窗口中的所有子控件
        if child is None:
            for child in self.findChildren(QtWidgets.QWidget):
                # 检查控件类型并禁用输入
                if isinstance(child, (QtWidgets.QLineEdit, QtWidgets.QPlainTextEdit, QtWidgets.QTextEdit)):
                    child.setReadOnly(True)
                    child.setFocusPolicy(QtCore.Qt.NoFocus)  # 禁止获得焦点
                # 如果控件是复合控件（如QGroupBox、QTabWidget等），递归禁用
                elif isinstance(child, QtWidgets.QWidget):
                    self.disable_all_inputs(child)
        else:
            for child in child.findChildren(QtWidgets.QWidget):
                # 检查控件类型并禁用输入
                if isinstance(child, (QtWidgets.QLineEdit, QtWidgets.QPlainTextEdit, QtWidgets.QTextEdit)):
                    child.setReadOnly(True)
                    child.setFocusPolicy(QtCore.Qt.NoFocus)
                elif isinstance(child, QtWidgets.QWidget):
                    self.disable_all_inputs(child)
        # self.logger.debug("禁用所有输入控件")
    # 恢复所有控件的输入功能
    def enable_all_inputs(self,child=None):
        if child is None:
            # 遍历当前窗口中的所有子控件
            for child in self.findChildren(QtWidgets.QWidget):
                # 检查控件类型并恢复输入功能
                if isinstance(child, (QtWidgets.QLineEdit, QtWidgets.QPlainTextEdit, QtWidgets.QTextEdit)):
                    child.setReadOnly(False)
                    child.setFocusPolicy(QtCore.Qt.StrongFocus)  # 恢复获得焦点功能
                # 如果控件是复合控件（如QGroupBox、QTabWidget等），递归恢复
                elif isinstance(child, QtWidgets.QWidget):
                    self.enable_all_inputs(child)
        else:
            for child in child.findChildren(QtWidgets.QWidget):
                # 检查控件类型并恢复输入功能
                if isinstance(child, (QtWidgets.QLineEdit, QtWidgets.QPlainTextEdit, QtWidgets.QTextEdit)):
                    child.setReadOnly(False)
                    child.setFocusPolicy(QtCore.Qt.StrongFocus)
                elif isinstance(child, QtWidgets.QWidget):
                    self.enable_all_inputs(child)
        # self.logger.debug("恢复所有输入控件")

import sys
import logging


def setup_logging():
    logger = logging.getLogger('moxibustion')
    logger.setLevel(logging.INFO)

    # 创建文件处理器
    fh = logging.FileHandler('moxibustion.log', encoding='utf-8')
    fh.setLevel(logging.INFO)

    # 创建格式化器
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    fh.setFormatter(formatter)

    # 将处理器添加到logger
    logger.addHandler(fh)

    return logger


def main():
    # 设置日志
    logger = setup_logging()
    ShareInfo.logger = logger

    # 创建QApplication实例
    app = QApplication(sys.argv)

    # 创建主窗口实例
    window = Win_Main()

    # 显示窗口
    window.show()

    # 启动应用程序的事件循环
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
