from PyQt5.QtWidgets import *
import pyqtgraph as pg
from PyQt5.QtCore import Qt
# 数据的可视化，pyqtgraph的用法
from myplotwidget import myPlotWidget
import myplotwidget as mp
from share import ShareInfo


# 负责画轨迹图
class Menu3:
    def __init__(self, ui):
        super(Menu3, self).__init__()
        self.ui = ui
        self.gridlayout = QGridLayout(self.ui)  # 继承容器groupBox

    def init_plot(self):
        pg.setConfigOption("background", "#000000")
        pg.setConfigOptions(antialias=True)
        self.pen1 = pg.mkPen({"color": (255, 255, 255), "width": 1})
        self.pen2 = pg.mkPen({"color": (0, 242, 255), "width": 1})
        self.pen4_1=pg.mkPen({"color": (255, 0, 0), "width": 0.5})
        self.pen4_2= pg.mkPen({"color": (0, 255, 0), "width": 0.5})
        # self.symbol1=pg.mkBrush({'symbol':'o','color':(110,245,255),'width':1})
        # self.symbol1=pg.mk
        # self.label = pg.TextItem(text="x:{},y:{}".format(0,0),anchor=(1,0))  # 设置label用于跟随鼠标显示横纵坐标有效值
        self.plot1 = myPlotWidget()
        self.plot1.setTitle("front_x")
        self.plot2 = myPlotWidget(title="front_y")
        self.plot3 = myPlotWidget(title="above_x")
        self.plot4 = myPlotWidget(title="above_y")

        #####################后来改的
        self.plotFullScreen = False  # 判断当前widget是否全屏
        self.plotFullScreenWidget = myPlotWidget()  # 创建一个全屏的widget
        # self.plotFullScreenWidget.setFullScreen(1)
        self.plotFullScreenWidget.hide()  # 不用的时候隐藏起来
        self.plotFullScreenWidget.plotDoubleClickedItem.connect(
            self.plotDoubleClicked
        )  # 双击响应
        self.plot1.plotDoubleClickedItem.connect(self.plotDoubleClicked)  # 双击响应
        self.plot2.plotDoubleClickedItem.connect(self.plotDoubleClicked)  # 双击响应
        self.plot3.plotDoubleClickedItem.connect(self.plotDoubleClicked)  # 双击响应
        self.plot4.plotDoubleClickedItem.connect(self.plotDoubleClicked)  # 双击响应
        #######################后来改的

        self.plot1.showGrid(x=True, y=True)  # 设置网格
        self.plot2.showGrid(x=True, y=True)  # 设置网格
        self.plot3.showGrid(x=True, y=True)  # 设置网格
        self.plot4.showGrid(x=True, y=True)  # 设置网格

        # self.plot1.setXRange(0,1000,padding=0)
        # self.plot1.setYRange(0,1000,padding=0)
        # 添加绘图部件到线图部件的网格布局层
        self.gridlayout.addWidget(self.plot1, 0, 0, 100, 100)
        self.gridlayout.addWidget(self.plot2, 0, 100, 100, 100)
        self.gridlayout.addWidget(self.plot3, 100, 0, 100, 100)
        self.gridlayout.addWidget(self.plot4, 100, 100, 100, 100)
        ticks_x = []
        ticks_y = []
        ticks_right = []
        for i in range(0, 1300, 50):
            ticks_x.append(i)
        for i in range(0, 800, 50):
            ticks_y.append(i)
        for i in range(0, 10000, 50):
            ticks_right.append(i)
        # ticks=[0,50,100,150,200,250,300,350,400,500,600,700,800,900,1000,1100,1200,1300,1400,1500,1600,1700,1800,1900]

        ay1 = self.plot1.getAxis("left")
        ay1.setTicks([[(v, str(v)) for v in ticks_x]])

        ay2 = self.plot2.getAxis("left")
        ay2.setTicks([[(v, str(v)) for v in ticks_y]])

        ay3 = self.plot3.getAxis("left")
        ay3.setTicks([[(v, str(v)) for v in ticks_x]])

        ay4 = self.plot4.getAxis("left")
        ay4.setTicks([[(v, str(v)) for v in ticks_y]])

        ay1_1 = self.plot1.getAxis("bottom")
        # ticks=[0,50,100,150,200,250,300,350,400,500,600,700,800,900,1000,1100,1200,1300,1400,1500,1600,1700,1800,1900]
        ay1_1.setTicks([[(v, str(v)) for v in ticks_right]])
        ay2_1 = self.plot2.getAxis("bottom")
        ay2_1.setTicks([[(v, str(v)) for v in ticks_right]])
        ay3_1 = self.plot3.getAxis("bottom")
        ay3_1.setTicks([[(v, str(v)) for v in ticks_right]])
        ay4_1 = self.plot4.getAxis("bottom")
        ay4_1.setTicks([[(v, str(v)) for v in ticks_right]])

    def plotDoubleClicked(self, text):
        if self.plotFullScreen:
            ShareInfo.logger.info("双击缩小了")
            self.gridlayout.takeAt(0).widget().setParent(None)
            self.gridlayout.addWidget(self.plot1, 0, 0, 68, 68)
            self.gridlayout.addWidget(self.plot2, 0, 68, 68, 68)
            self.gridlayout.addWidget(self.plot3, 68, 0, 68, 68)
            self.gridlayout.addWidget(self.plot4, 68, 68, 68, 68)
        else:
            ShareInfo.logger.info("双击放大了")
            while self.gridlayout.count():
                self.gridlayout.takeAt(0).widget().setParent(None)
            self.gridlayout.addWidget(mp.currentPlot, 0, 0)
        self.plotFullScreen = not self.plotFullScreen


class AddDialog(QDialog):
    """Add Contact dialog."""

    def __init__(self, parent=None):
        """Initializer."""
        super().__init__(parent=parent)
        self.setWindowTitle("删除考试手法")
        self.vbox = QVBoxLayout()
        self.setLayout(self.vbox)
        self.data = None  # 手法
        self.setupUI()

    def setupUI(self):
        """Setup the Add Contact dialog's GUI."""
        # Create line edits for data fields
        self.nameField = QLineEdit()
        self.nameField.setObjectName("name")
        layout = QFormLayout()
        layout.addRow("手法名称:", self.nameField)

        self.vbox.addLayout(layout)
        # Add standard buttons to the dialog and connect them
        self.buttonsBox = QDialogButtonBox(self)
        self.buttonsBox.setOrientation(Qt.Horizontal)
        self.buttonsBox.setStandardButtons(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        self.buttonsBox.accepted.connect(self.accept)
        self.buttonsBox.rejected.connect(self.reject)
        self.vbox.addWidget(self.buttonsBox)

    def accept(self):
        super().accept()

        """Accept the data provided through the dialog."""
        # 接受这个数据后的逻辑处理函数!
        if self.nameField.text():
            self.data = self.nameField.text()
            return

        else:
            messageBox = QMessageBox.warning(
                self,
                "Warning!",
                "待删除热敏灸手法为空!",
                QMessageBox.Ok | QMessageBox.Cancel,
            )

            if messageBox == QMessageBox.Ok:
                return
            else:
                return
