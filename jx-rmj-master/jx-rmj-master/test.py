from PyQt5.QtWidgets import QApplication, QMainWindow

from testUI import Ui_MainWindow
import math
import numpy as np
float_formatter = lambda x: "%.2f" % x
np.set_printoptions(formatter={'float_kind': float_formatter})
import matplotlib.pyplot as plt
class test(QMainWindow,Ui_MainWindow):

    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.pushButton.clicked.connect(self.push1)


    def push1(self):
        print(type(self.spinBox.value()))
        print(self.spinBox.value())
        print(self.spinBox.value()==0)
        # if self.spinBox.value() ==

if __name__ == '__main__':
    # app = QApplication([])
    # one = test()
    # one.show()1
    # app.exec_()
    # print(True == 1)  # True
    print(isinstance(2, int))
    #plt.savefig("Task2/img/T1.png")

