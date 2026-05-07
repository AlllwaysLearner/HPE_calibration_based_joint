import json
import sys
import time

from PyQt5 import uic
from PyQt5.QtCore import Qt, pyqtSignal, QThread
from PyQt5.QtWidgets import (QApplication,QWidget, QPushButton,
                             QLabel , QDesktopWidget, QVBoxLayout,
                             QHBoxLayout, QGroupBox,QRadioButton,
                             QLineEdit , QFormLayout,QStackedLayout,
                             QScrollArea)
class LoginThread(QThread):
    # 创建自定义信号,该信号对应的槽函数需要接收字符串
    start_login_signal = pyqtSignal(str)
    def __init__(self , sign):
        super().__init__()
        self.sign_complete = sign
    def login_by_requests(self,user_password_json):
        user_password_json = json.loads(user_password_json)
        print(user_password_json.get("user_name"))
        print(user_password_json.get("password"))
        self.sign_complete.emit("ok")

    def run(self):
        # 写一个死循环，让子线程保持运行，等待账号密码命令输入
        while True:
            print("子线程开启")
            time.sleep(1)

class MyWindow(QWidget):
    # 主线程接收子线程发送的信号
    login_status_signal = pyqtSignal(str)
    def __init__(self):
        super().__init__()
        self.init_ui()
    def init_ui(self):
        self.ui = uic.loadUi("learn.ui")
        # __dict__获取ui中的所有控件属性
        print(self.ui.__dict__)
        self.user_name = self.ui.lineEdit
        self.pswd = self.ui.lineEdit_2
        self.login_btn = self.ui.pushButton
        self.cancel = self.ui.pushButton_2
        self.text_browser = self.ui.textBrowser
        self.login_btn.clicked.connect(self.login) # 因为不是立即调用而是控件在接收信号时调用，则不能写self.login()

        self.login_status_signal.connect(self.login_status)

        # 创建一个子线程并run()运行 >> 等待发送信号，执行login_by_requests
        self.login_thread = LoginThread(self.login_status_signal)  # 把主线程的信号传入子线程，方便在子线程中调用信号
        # 绑定自线程信号  对象.信号.connect（槽）
        self.login_thread.start_login_signal.connect(self.login_thread.login_by_requests)
        self.login_thread.start()


    def login_status(self):
        self.text_browser.setText("接收成功")
        self.text_browser.repaint()
    def login(self):
        # 创建线程,此处线程必须全局变量，因为login函数调用结束后，其中的变量就是被释放内存，但是此时线程正在运行，会被强制关闭
        user_name = self.user_name.text()
        password = self.pswd.text()
        # 由于上面定义的必须接收字符串str ，此处不能用字典   让子线程中的信号发送激活
        self.login_thread.start_login_signal.emit(json.dumps({"user_name": user_name, "password": password}))


if __name__ == '__main__' :
    app = QApplication(sys.argv)

    w = MyWindow()
    w.ui.show()
    # 程序进行循环等待状态
    app.exec()
