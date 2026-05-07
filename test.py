import sys
from PyQt5.QtWidgets import QApplication,QMainWindow
from warning import Ui_Form

# 静态载入1
class mainwindow(QMainWindow):
    def __init__(self):
        super().__init__()
        # 实例化一个 Ui_MainWindow对象
        self.ui=Ui_Form()
       	# setupUi函数
       	# 这个函数很多地方说是初始化ui对象，我觉得直接翻译为“设置UI”
       	# 这样表明ui对象的实例化和设置（或者说加载）是完全不相干的两步
        self.ui.setupUi(self)
        # 这里使用的是 self.show(),和之后的区分一下
        self.show()

if __name__=="__main__":
    app=QApplication(sys.argv)
    window=mainwindow()
    sys.exit(app.exec_())
