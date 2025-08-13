import pandas as pd
from PyQt5.QtWidgets import QMessageBox
import hashlib

# 所有的操作都是针对用户，即user.csv表，跟exam没有任何关系，莫被命名误导
class Useradmin():
    # 参数：用户信息表路径
    def __init__(self,ui,filePath):
        # super(Useradmin,self).__init__() 因为没有继承，所以可以注释掉
        self.filePath=filePath
        self.ui=ui
    def init_exam(self):#初始化
        get_data = {"uname": ["uname"],"pwd":["pwd"]}
        df1 = pd.DataFrame(data=get_data)
        df1.to_csv(self.filePath, index=False, header=False)  # 覆盖写

        self.define_exam(["admin"],["jxrmj"])
        self.define_exam(["1号考生"],["123456"])

    def define_exam(self,uname,pwd):  # 写入
        pwd = hash_code(pwd[0])
        get_data = {"uname": uname, "pwd": pwd}
        df1 = pd.DataFrame(data=get_data)
        df1.to_csv(self.filePath, index=False, mode="a", header=False)  # 追加写

    def show_exam(self):  # 展示
        data_info = pd.read_csv(self.filePath)
        uname = data_info["uname"].tolist()
        pwd = data_info["pwd"].tolist()
        return uname,pwd

    def find_exam(self,user_info):#返回索引
        data_info = pd.read_csv(self.filePath)
        data=data_info["uname"].tolist()

        for i,j in enumerate(data):
            if user_info==j:
                return i
        return None

    # 参数：user_info就是name
    def refresh_exam(self,user_info):#根据索引，删除列，然后初始化，重新写入！
        index=self.find_exam(user_info)
        if index !=None:
            data_info = pd.read_csv(self.filePath)
            new = data_info.drop(index)
            self.init_exam()

            df1 = pd.DataFrame(data=new)
            df1.to_csv(self.filePath, index=False, mode="a", header=False)
        else:
            QMessageBox.information(self.ui, 'Warning!', '此用户不存在!', QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)

def hash_code(pwd):
    pwd = str(pwd)
    password = pwd
    hash_password = hashlib.sha256(password.encode("utf-8")).hexdigest()
    return hash_password
