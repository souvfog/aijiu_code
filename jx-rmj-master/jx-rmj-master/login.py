from PyQt5.QtWidgets import QApplication

from Menu0 import Useradmin, hash_code
from register import Win_register
from window import *
from loginUI import Ui_Login
class Win_login(QMainWindow,Ui_Login):
    def __init__(self):
        super().__init__()
        # 从文件中加载ui
        self.setupUi(self)
        self.btn_login.clicked.connect(self.onSignIn)
        self.btn_exit.clicked.connect(self.SignExit)
        self.btn_register.clicked.connect(self.Register)
        self.edit_upwd.returnPressed.connect(self.onSignIn)
        self.filepath= "./test_data/user.csv"
        self.user_info=Useradmin(self,self.filepath)
        self.mediaLogin = LoadMedia(None) # 语音线程
    #
    def onSignIn(self):
        username = self.edit_uname.text().strip()
        password = self.edit_upwd.text().strip()
        PASSWORD = password
        # password = [password]
        password = hash_code(password)

        unames, pwds = self.user_info.show_exam()

        self.account_dict = {}
        for i in range(len(unames)):
            self.account_dict[unames[i]] = str(pwds[i])
        if username not in unames:
            QMessageBox.information(self, '登录出错', '用户不存在', QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
        elif password == self.account_dict[username]:
            # 进入首页
            ShareInfo.main = Win_Main()
            ShareInfo.main.uname = username
            ShareInfo.main.password = PASSWORD
            ShareInfo.main.label_uname.setText(ShareInfo.main.uname)

            self.hide()
            ShareInfo.main.show()
            self.edit_upwd.setText("")
            # self.mediaLogin.text = "登录成功,欢迎{}来到热敏灸考核系统！".format(username)
            # self.mediaLogin.start()

        else:
            QMessageBox.information(self, '登录出错', '密码错误', QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)

    def Register(self):
        ShareInfo.register=Win_register()
        ShareInfo.register.show()
        self.hide()

    # 定义退出函数
    def SignExit(self):
        QApplication.instance().exit()
        # “退出”用户数据就会复原
        # self.user_info.init_exam()