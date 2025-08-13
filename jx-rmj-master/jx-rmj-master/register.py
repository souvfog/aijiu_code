from PyQt5.QtWidgets import QApplication
from Menu0 import Useradmin
from window import *
from registerUI import Ui_Register
import os
class Win_register(QMainWindow,Ui_Register):
    def __init__(self):
        super().__init__()
        #从文件中加载ui
        self.setupUi(self)

        self.btn_start.clicked.connect(self.onRegister)
        self.btn_reset.clicked.connect(self.onReset)
        self.edit_upwd.returnPressed.connect(self.onRegister)
        self.btn_cancel.clicked.connect(self.link_clicked)  # 针对链接点击事件

        self.filepath= "test_data/user.csv"
        self.user_info=Useradmin(self,self.filepath)


    def link_clicked(self):
        ShareInfo.login.show()
        self.hide()

    #
    def onReset(self):
        self.edit_uname.clear()
        self.edit_upwd.clear()
        self.edit_upwd_confirm.clear()

    def onRegister(self):
        # 输入注册用户名,密码
        username = self.edit_uname.text().strip()
        password = self.edit_upwd.text().strip()
        password_confirm = self.edit_upwd_confirm.text().strip()

        if not username:
            QMessageBox.information(self, '注册失败', '用户名为空!', QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            self.onReset()
        elif not password:
            QMessageBox.information(self, '注册失败', '密码为空!', QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            self.onReset()
        elif not password_confirm:
            QMessageBox.information(self, '注册失败', '确认密码为空!', QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            self.onReset()
        else:
            if password == password_confirm:
                # 是否已经注册过
                flag=self.user_info.find_exam(username)
                if flag is None:
                # 写入csv数据表中
                    self.user_info.define_exam([username],[password])
                    # **************改（徐） 注册后分别在imgs和test_data文件夹下新建用户名文件夹
                    imgsDir=os.path.join('imgs',username)
                    dataDir=os.path.join('test_data',username)
                    if os.path.exists(imgsDir):
                        shutil.rmtree(imgsDir)
                    if os.path.exists(dataDir):
                        shutil.rmtree(dataDir)
                    os.mkdir(imgsDir)
                    os.mkdir(dataDir)

                    ShareInfo.login.show()
                    ShareInfo.login.edit_uname.setText(username)
                    self.hide()
                else:
                    QMessageBox.information(self, '注册失败', '用户已存在!', QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
                    self.onReset()
            else:
                QMessageBox.information(self, '注册失败', '两次输入的密码不一致!', QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
                self.onReset()

    # 定义退出函数
    def SignExit(self):
        QApplication.instance().exit()