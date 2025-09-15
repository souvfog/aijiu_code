import sys
from PyQt5.QtWidgets import QApplication
from log import logger_init     #log.py
from login import Win_login     #login.py
from share import ShareInfo     #share.py
from window import Win_Main     #window.py
# coding=utf-8
if __name__ == '__main__':
    #如果命令行参数数量
    if len(sys.argv) == 4:

        app = QApplication(sys.argv)    #创建了一个QApplication实例。QApplication实例必须在创建和显示任何窗口之前创建
        ShareInfo.logger = logger_init()  # 日志
        ShareInfo.login = Win_login()
        ShareInfo.main = Win_Main()
        # 获取用户名和密码
        username = sys.argv[1]
        password = sys.argv[2]
        num = sys.argv[3]
        ShareInfo.logger.info(f"命令行启动程序 - 用户: {username}, 页面: {num}")
        # 下面这两行将用户名和密码设置到登录窗口的相应文本框中
        ShareInfo.login.edit_uname.setText(username)
        ShareInfo.login.edit_upwd.setText(password)

        # 自动调用登录方法
        ShareInfo.login.onSignIn()
        # 模拟点击btn_menu2按钮
        ShareInfo.main.stackedWidget.setCurrentIndex(int(num))
        if int(num)==1:#科目录入页面
            ShareInfo.main.InputorExam=1
        elif int(num)==2:#Ai考试页面
            ShareInfo.main.InputorExam=2
            ShareInfo.main.mode=0
        elif int(num)==5: #围栏考试页面
            ShareInfo.main.InputorExam=2
            ShareInfo.main.mode = 1
        elif int(num) == 6:  # 训练中心页面
            ShareInfo.main.InputorExam=3

        app.exec_()

    else:
        ShareInfo.logger = logger_init()  # 日志
        ShareInfo.logger.info("正常启动程序")
        import verify, verify_function
        ret = verify_function.check_activate()  # 验证激活码
        app = QApplication([])
        if ret is True:  # 验证通过
            ShareInfo.login = Win_login()
            ShareInfo.login.show()
        else:  # 验证失败
            ShareInfo.verifyPage = verify.Win_verify()
            ShareInfo.verifyPage.show()

        app.exec_()


#id:8893aac41bd2227130c5b36de40513619de0f67a
#7b478149410c58da7fc16945e27ef7947467e96c622830a68e3ff0532d47083e
#admin
#jxrmj