from pyqtgraph import PlotWidget
from PyQt5.QtCore import Qt, pyqtSignal


currentPlot = None


class myPlotWidget(PlotWidget):
    plotDoubleClickedItem = pyqtSignal(str)  # 创建双击信号

    def __init__(self, **kargs):
        super().__init__(**kargs)

    def mouseDoubleClickEvent(self, QMouseEvent):  # 双击事件
        global currentPlot
        currentPlot = self
        self.plotDoubleClickedItem.emit("double clicked")
