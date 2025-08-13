import socket
import uuid
import hashlib
import hmac
import sqlite3
import winreg
import datetime
import http.client
import time
import psutil
import urllib3
from getmac import get_mac_address
from share import ShareInfo

# # 返回本机正在使用的网卡的ip地址
# def getIpAddress():
#     # 获取本机主机名
#     hostname = socket.gethostname()
#     # 获取本机IP地址
#     ip_address = socket.gethostbyname(hostname)
#     return ip_address
#
# # 判断当前主机的联网情况
# def is_net():
#     try:
#         http = urllib3.PoolManager()
#         http.request('GET', 'https://baidu.com')
#         return True
#     except Exception as e:
#         return False
#
# # 返回值总共存在3种情况：
# # 1、成功获取到正在使用的网卡的mac地址
# # 2、当前处于断网状态、ip地址没有静态配置，那就根据windows系统的特性，根据命名获取用户默认使用的网卡mac地址
# # 3、以上两种都失败了，那就任挑一种mac地址
# def get_mac_by_ip(ip_address):
#     ShareInfo.logger.info("当前IP地址：{}".format(ip_address))
#
#     if is_net():  # 已联网
#         ShareInfo.logger.info("联网状态：已联网")
#         return get_mac_address(ip=ip_address)
#     else:  # 未联网
#         ShareInfo.logger.info("联网状态：未联网")
#         temp1 = []
#         temp2 = []
#         dic = psutil.net_if_addrs()
#         for adapter in dic:
#             snicList = dic[adapter]
#             mac = '无 mac 地址'
#             ipv4 = '无 ipv4 地址'
#             ipv6 = '无 ipv6 地址'
#             for snic in snicList:
#                 if snic.family.name in {'AF_LINK', 'AF_PACKET'}:
#                     mac = snic.address
#                 elif snic.family.name == 'AF_INET':
#                     ipv4 = snic.address
#                 elif snic.family.name == 'AF_INET6':
#                     ipv6 = snic.address
#             # print('%s, %s, %s, %s' % (adapter, mac, ipv4, ipv6))
#             #
#             if 'WLAN' in adapter.upper():  # 备选
#                 temp1.append(mac)
#             else:
#                 temp2.append(mac)
#         # 是否存在备选情况
#         if len(temp1) > 0:
#             return temp1[0]
#         else:
#             return temp2[0]

#获取网络时间，双重保障
def get_webservertime():
    conn=http.client.HTTPConnection('www.baidu.com')
    conn.request("GET", "/")
    r=conn.getresponse()
    #r.getheaders() #获取所有的http头
    ts=r.getheader('date') #获取http头date部分
    #将GMT时间转换成北京时间
    ltime=time.strptime(ts[5:25], "%d %b %Y %H:%M:%S")
    ttime=time.localtime(time.mktime(ltime)+8*60*60)
    dat="%u-%02u-%02u"%(ttime.tm_year,ttime.tm_mon,ttime.tm_mday) #2025-05-10
    tm="time %02u:%02u:%02u"%(ttime.tm_hour,ttime.tm_min,ttime.tm_sec)
    return dat


def get_device_id(count):
    ############原方法
    # mac = uuid.getnode()
    # mac_address = ":".join(("%012X" % mac)[i: i + 2] for i in range(0, 12, 2))
    ############更新后的方法
    # mac_address = get_mac_by_ip(getIpAddress())  # # 18:47:3D:42:E0:17
    ############第3种方法
    # # 方法1：
    # #  打开注册表路径（仅限win10 64位系统，32位系统会有变化）
    # key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
    #                      r'SOFTWARE\Microsoft\Cryptography',0,
    #                      winreg.KEY_READ | winreg.KEY_WOW64_64KEY)
    #
    # # 读取MachineGuid，这个是每个windows系统的ID，这个与设置中显示的设备ID我不知道有什么区别
    # value = winreg.QueryValueEx(key, 'MachineGuid')[0]

    # 方法2：
    key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                         r'SOFTWARE\Microsoft\SQMClient', 0,
                         winreg.KEY_READ | winreg.KEY_WOW64_64KEY)
    # 83F2A847:5BF3:414E:93CF:1436821C8BC4
    value = winreg.QueryValueEx(key, 'MachineId')[0].replace('{', '').replace('}', '').replace('-', ':')
    #  关闭注册表
    winreg.CloseKey(key)

    sha = hashlib.sha1()
    # sha.update(f"{mac_address}".encode())
    # 设备id不再只跟注册表中的系统id有关，还要加上count，同一台电脑能有多个设备id，激活码也能有多个
    sha.update(f"{value+str(count)}".encode())

    return sha.hexdigest()

# def get_device_id1():
#     mac = uuid.getnode()
#     mac_address = ":".join(("%012X" % mac)[i: i + 2] for i in range(0, 12, 2))  # # 18:47:3D:42:E0:18
#     sha = hashlib.sha1()
#     sha.update(f"{mac_address}".encode())
#
#     return sha.hexdigest()

# def get_device_id2():
#     # # 方法1：
#     # #  打开注册表路径（仅限win10 64位系统，32位系统会有变化）
#     # key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
#     #                      r'SOFTWARE\Microsoft\Cryptography',0,
#     #                      winreg.KEY_READ | winreg.KEY_WOW64_64KEY)
#     #
#     # # 读取MachineGuid，这个是每个windows系统的ID，这个与设置中显示的设备ID我不知道有什么区别
#     # value = winreg.QueryValueEx(key, 'MachineGuid')[0]
#
#     # 方法2：
#     key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
#                          r'SOFTWARE\Microsoft\SQMClient', 0,
#                          winreg.KEY_READ | winreg.KEY_WOW64_64KEY)
#     # 83F2A847:5BF3:414E:93CF:1436821C8BC4
#     value = winreg.QueryValueEx(key, 'MachineId')[0].replace('{', '').replace('}', '').replace('-', ':')
#     #  关闭注册表
#     winreg.CloseKey(key)
#
#     sha = hashlib.sha1()
#     sha.update(f"{value}".encode())
#
#     return sha.hexdigest()


# 设备id
def get_activate_code(id: str):
    return hmac.new(id.encode(), b"jx_xmj",hashlib.md5).hexdigest()


# 激活页面，意味着用户未在本机成功激活过
def activate(a_code):
    flag = False
    with sqlite3.connect("./test_data/data.db") as conn:
        cur = conn.cursor()
        # 先清空表格，再插入数据
        cur.execute("select * from activate_table")
        rows = cur.fetchall()
        for row in rows:
            if row[5]==1 and row[1]==a_code:  # 首次激活成功
                cur.close()
                # 生成deadline
                # 设置使用期限
                time_now = datetime.date.today().strftime('%Y-%m-%d')  # 2024-05-06
                use_time = 1  # 使用期限，时分就不考虑了
                deadline = time_now.replace(time_now[0:4],str(int(time_now[0:4])+use_time))
                cur = conn.cursor()
                cur.execute(f"update activate_table set deadline='{deadline}',last_start='{time_now}' where device_id='{row[0]}'")
                cur.close()
                #
                ShareInfo.out_deadline = 0
                flag = True

        cur.close()
        return flag

# 判断是否已经激活过
def check_activate():
    with sqlite3.connect("./test_data/data.db") as conn:  # 如果文件不存在，会自动创建
        cur = conn.cursor()
        cur.execute(
            "create table if not exists activate_table ("
            "device_id varchar(50) primary key,"  # 设备ID
            "activate_node varchar(100),"  # 激活码
            "deadline varchar(12),"   # 截止日期
            "last_start varchar(12),"  # 上一次启动时间
            "count int,"  # 该激活码属于第count次激活
            "is_use int)"  # 该激活码是否在用，1表示在用，0表示已过期
        )
        cur.close()


        cur = conn.cursor()
        cur.execute("select * from activate_table")
        # values: list[tuple[str]] = cursor.fetchall()  # fetchall返回二元元组((1,2),(3,4))
        rows = cur.fetchall()

        if len(rows) == 0:  # 表中无数据，需要初始化第一条数据
            cur.close()
            count = 1  # 第一次使用
            device_id = get_device_id(count)
            #print(device_id)
            activate_code = get_activate_code(device_id)
            #print(activate_code)
            #
            cur = conn.cursor()
            cur.execute(f"insert into activate_table values('{device_id}','{activate_code}','{0}','{0}','{count}','{1}')")
            ShareInfo.logger.info("成功生成第一条激活码记录")
            ShareInfo.out_deadline = 0
            cur.close()
            return False
        else:  # 表中有数据
            time_now = datetime.date.today().strftime('%Y-%m-%d')
            # 如果联了网的话，获取网络标准时间
            web_date = time_now #将网络时间初始化为系统时间
            try:
                web_date = get_webservertime()
                ShareInfo.logger.info("连接上了网络，附加用网络时间判断是否超时")
                print(web_date)
            except:
                ShareInfo.logger.info("没连接网络，不用网络时间判断")
            for row in rows:
                print("#################")
                print(row)
                # 本机激活码
                activate_code = get_activate_code(get_device_id(row[4]))  # row[4]即表中第5列的值，count值
                if row[5] == 1 and row[1] == activate_code:  # 寻找数据表中存储的激活码是否与本机激活码一样（已验证过）
                    #这里验证的方法是双重判断：（1）判断是否 上次登陆时间<系统时间<设置的期限  （2）联网判断是否当前网络时间<设置期限
                    if row[2] >= time_now >= row[3] and web_date<=row[2]:  # 是否在使用期限内，系统时间是否遭到人为篡改
                        ShareInfo.logger.info("已注册的产品")
                        cur.close()
                        # 更新last_start
                        cur = conn.cursor()
                        cur.execute(f"update activate_table set last_start='{time_now}' where device_id='{row[0]}'")
                        cur.close()
                        return True
                    else:  # 超出使用期限
                        ShareInfo.logger.info("超出使用期限")
                        ShareInfo.out_deadline = 1  # 超出使用期限
                        cur.close()
                        # 已过期，需要修改状态
                        cur = conn.cursor()
                        count = row[4]+1
                        cur.execute(f"update activate_table set is_use='{0}' where device_id='{row[0]}'")
                        cur.close()
                        # 开始插入新数据
                        cur = conn.cursor()
                        device_id = get_device_id(count)
                        activate_code = get_activate_code(device_id)
                        cur.execute(f"insert into activate_table values('{device_id}','{activate_code}','{0}','{0}','{count}','{1}')")
                        cur.close()
                        ShareInfo.logger.info("成功插入一条新的激活码记录")
                        return False
            cur.close()
            return False

