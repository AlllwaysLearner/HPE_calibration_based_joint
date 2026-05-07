import sys
import time

from PyQt5 import uic
from PyQt5.QtCore import Qt,pyqtSignal
from PyQt5.QtWidgets import (QApplication,QWidget, QPushButton,
                             QLabel , QDesktopWidget, QVBoxLayout,
                             QHBoxLayout, QGroupBox,QRadioButton,
                             QLineEdit , QFormLayout,QStackedLayout,
                             QScrollArea)
from PyQt5.QtGui import QIcon
class MyWindow(QWidget):
    def __init__(self):
        # 首先调用原来父类的__init__方法
        super().__init__()
        self.resize(600,300)
        self.setWindowTitle("垂直布局")

        # 创建布局器
        layout = QVBoxLayout()

        layout.addStretch(1)
        btn1 = QPushButton("按钮1")
        layout.addWidget(btn1)

        btn2 = QPushButton("按钮2")
        layout.addWidget(btn2)

        btn3 = QPushButton("按钮3")
        layout.addWidget(btn3)
        # 在最后加个弹簧伸缩器,按钮会被集中往上顶,参数是弹力强度比例关系
        layout.addStretch(2)
        # 让实例化的类使用layout布局器
        self.setLayout(layout)

class Vwindow(QWidget):
    def __init__(self):
        # 首先调用父类init
        super().__init__()
        # 其次调用本类init
        self.init_ui()
    def init_ui(self):
        container = QVBoxLayout()

        # 创建一个组
        hobby = QGroupBox("爱好")
        v_layout = QVBoxLayout()
        btn1 = QRadioButton("抽烟")
        btn2 = QRadioButton("喝酒")
        btn3 = QRadioButton("烫头")

        v_layout.addWidget(btn1)
        v_layout.addWidget(btn2)
        v_layout.addWidget(btn3)

        hobby.setLayout(v_layout)

        # 创建一个组
        gender = QGroupBox("性别")

        h_layout = QHBoxLayout()
        btn4 = QRadioButton("男")
        btn5 = QRadioButton("女")

        h_layout.addWidget(btn4)
        h_layout.addWidget(btn5)

        gender.setLayout(h_layout)

        edit = QLineEdit()
        edit.setPlaceholderText("setPlaceholderText即如果没输入，则默认显示的文本")
        # 添加普通控件，使用addWidget,如果添加布局器，使用Layout(),gird属于layout
        container.addWidget(hobby)
        container.addWidget(gender)
        container.addWidget(edit)
        self.setLayout(container)

class Formwd(QWidget):
    def __init__(self):
        super().__init__()
        self.init_form()
    def init_form(self):
        self.setFixedSize(300,150)
        self.setWindowTitle("表单布局")
        container = QVBoxLayout()
        form_Layout = QFormLayout()

        edit = QLineEdit()
        edit.setPlaceholderText("请输入账号")
        form_Layout.addRow("账号:",edit)

        code = QLineEdit()
        code.setPlaceholderText("请输入密码")
        form_Layout.addRow("密码:",code)

        container.addLayout(form_Layout)

        login_btn = QPushButton("登录")
        login_btn.setFixedSize(100,30)

        container.addWidget(login_btn,alignment=Qt.AlignRight)
        self.setLayout(container)

class Window1(QWidget):
    def __init__(self):
        super().__init__()
        # 加self 来设置父类
        QLabel("stack1所显示的东西", self)
        self.setStyleSheet("background-color:green;")
class Window2(QWidget):
    def __init__(self):
        super().__init__()
        QLabel("stack2现实的东西",self)
        self.setStyleSheet("background-color:red;")
class StackWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.create_stack_layout()
        self.init_ui()
    def create_stack_layout(self):
        # 由于其他方法中可能会用到该stack_layout，则需要self.来变为全局变量
        self.stack_layout = QStackedLayout()
        win1 = Window1()
        win2 = Window2()
        # 两个widget加入进layout
        self.stack_layout.addWidget(win1)
        self.stack_layout.addWidget(win2)
    def init_ui(self):
        self.setFixedSize(300, 270)
        container = QVBoxLayout()

        # 创建一个空Widget,颜色灰色
        widget = QWidget()
        # 其中包括stack布局器
        widget.setLayout(self.stack_layout)
        widget.setStyleSheet("background-color:grey;")

        btn_press1 = QPushButton("抽屉1")
        btn_press2 = QPushButton("抽屉2")
        # 对象.信号.connect(槽)
        btn_press1.clicked.connect(self.clicked_btn1)
        btn_press2.clicked.connect(self.clicked_btn2)

        container.addWidget(widget)
        container.addWidget(btn_press1)
        container.addWidget(btn_press2)

        self.setLayout(container)
    def clicked_btn1(self):
        # 设置当前布局器的索引值为0
        self.stack_layout.setCurrentIndex(0)
    def clicked_btn2(self):
        self.stack_layout.setCurrentIndex(1)

# 上述所继承的QWidget父类，没有划分工具栏、菜单栏等等东西
# QMainWindow是QWidget的子类，划分了上述
# 显示窗口在屏幕中央
def center_xy(w):
    center = QDesktopWidget().availableGeometry().center()
    x = center.x()
    y = center.y()
    # 获取w的宽高
    print(w.frameGeometry())
    print(w.frameGeometry().getRect())
    # 得到一个元组 ,分别是w的x,y,w,h
    _, _, width, height = w.frameGeometry().getRect()
    w.move(int(x-width/2), int(y-height/2))

class SelfSignal(QWidget):
    # 声明自定义信号，放在函数外面
    MySignal = pyqtSignal(str)
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.msg_history = list()
    def init_ui(self):
        self.setFixedSize(600,300)
        container = QVBoxLayout()

        self.msg = QLabel("")
        self.msg.resize(500,15)
        self.msg.setWordWrap(True)
        self.msg.setAlignment(Qt.AlignTop) # 文字靠上
        self.msg.setStyleSheet("background-color:yellow")

        # 创建一个滚动对象
        scroll = QScrollArea()
        # 监控msg滚动
        scroll.setWidget(self.msg)

        # 创建垂直布局，滚动对象QScroll一定要配合布局器使用，垂直布局器
        v_layout = QVBoxLayout()
        v_layout.addWidget(scroll)

        #创建水平布局器
        h_layout = QHBoxLayout()
        btn = QPushButton("开始检测", self)
        h_layout.addStretch(1)
        h_layout.addWidget(btn)
        h_layout.addStretch(1)
        btn.clicked.connect(self.check)

        container.addLayout(v_layout)
        container.addLayout(h_layout)
        self.setLayout(container)

        self.MySignal.connect(self.slot)
    def check(self):
        for i ,ip in enumerate(["192.168.1.%d" % x for x in range(1,255)]):
            msg = "模拟，正在检查%s上的漏洞..." % ip
            print(msg)
            if i %5 ==3:
                self.MySignal.emit(msg+"发现漏洞")
            time.sleep(0.01)
    def slot(self,message):
        print(message)
        self.msg_history.append(message)
        self.msg.setText("<br>".join(self.msg_history))# 换行加入
        self.msg.resize(500,self.msg.frameSize().height()+15)
        self.msg.repaint()# 更新一下

if __name__ == '__main__' :
    app = QApplication(sys.argv)
    # sys.argv是当程序运行时给程序传入的参数
    # w = MyWindow()
    # v = Vwindow()
    # f = Formwd()
    # s = StackWindow()
    sign = SelfSignal()
    # sign.move(0, 0) # 首先固定在左上角

    # 调整在屏幕中心
    # center_xy(sign)

    sign.show()

    # ui = uic.loadUi('learn.ui')
    # ui.show()
    # 程序进行循环等待状态
    app.exec()
