import sqlite3

from window import *
from verifyUI import Ui_verify
import verify_function
from login import Win_login


class Win_verify(QMainWindow, Ui_verify):
    def __init__(self):
        super().__init__()
        # 从文件中加载ui
        self.setupUi(self)
        # 本地设备id
        self.device_id = None
        # 本地生成的激活码
        # self.activate_code = None
        self.set_device_id()
        self.btn_activate.clicked.connect(self.verify)
        self.btn_exit.clicked.connect(self.close)

    # 初始化输入框
    def set_device_id(self):
        with sqlite3.connect("./test_data/data.db") as conn:  # 如果文件不存在，会自动创建
            cur = conn.cursor()
            cur.execute("select * from activate_table")
            rows = cur.fetchall()
            for row in rows:
                activate_code = verify_function.get_activate_code(verify_function.get_device_id(row[4]))  # row[4]即表中第5列的值，count值
                if row[5] == 1 and row[1] == activate_code:  # 寻找数据表中存储的激活码是否与本机激活码一样（已验证过）
                    self.device_id = row[0]
            cur.close()
        #
        self.le_device_id.setText(f'{self.device_id}')
        self.le_activation_code.setText('')
        ShareInfo.logger.info(self.le_device_id.text())
        #
        if ShareInfo.out_deadline == 1:
            QMessageBox.information(self, '提示', '软件已到期，请联系管理员！！',
                                    QMessageBox.Yes | QMessageBox.No,
                                    QMessageBox.Yes)

    # 验证激活
    def verify(self):
        # 文本读入的激活码（用户输入的）
        a_code = self.le_activation_code.text()

        # ShareInfo.logger.info(a_code)
        ShareInfo.logger.info(self.device_id)

        # # 由设备id获取激活码（系统生成的，正确答案）
        # self.activate_code = verify_function.get_activate_code(self.device_id)

        ShareInfo.logger.info(f'a_code: {a_code}')
        # ShareInfo.logger.info(f'activate_code: {verify_function.get_activate_code(self.device_id)}')

        if verify_function.activate(a_code):
            ShareInfo.logger.info("激活成功！")
            QMessageBox.information(self, '提示', '设备已激活，请继续登录程序！！',
                                    QMessageBox.Yes | QMessageBox.No,
                                    QMessageBox.Yes)

            ShareInfo.out_deadline = 0  # 使用期重新开始
            ShareInfo.login = Win_login()
            ShareInfo.login.show()
            self.hide()
        else:
            ShareInfo.logger.info("激活失败")
            QMessageBox.information(self, '提示', '请确认输入正确的激活码!!',
                                    QMessageBox.Yes | QMessageBox.No,
                                    QMessageBox.Yes)
