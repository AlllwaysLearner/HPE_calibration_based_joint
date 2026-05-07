import json
import re
import sys
import numpy as np
import cv2, time
from threading import Thread

from PySide6.QtGui import QFont

from utils.utils_display import DisplayBody

from PySide6 import QtWidgets, QtCore, QtGui
from PySide6.QtCore import QFile, Qt, QTime
from utils.utils_mediapipe import MediaPipeBody
from PySide6.QtUiTools import QUiLoader
from qt_material import apply_stylesheet

from scipy.spatial.transform import Rotation as R
from scipy.spatial.transform import Rotation
from scipy.spatial import geometric_slerp
from scipy.interpolate import interp1d
# 创建一个代表无旋转的四元数，即初始用户方向
initialUserRot = R.from_quat([0, 0, 0, 1])

def linear_interpolation(vec1, vec2, t):
    """
    线性插值函数
    参数：
        vec1: 第一个向量
        vec2: 第二个向量
        t: 插值点，取值范围[0, 1]
    返回值：
        插值结果向量
    """
    # 创建线性插值函数
    lerp_func = interp1d([0, 1], np.vstack([vec1, vec2]), axis=0)
    # 进行线性插值
    lerped_vector = lerp_func(t)
    return lerped_vector

def look_rotation(right,upwards,forward):#x,y,z
    rot_matrix = np.column_stack((right, upwards, forward))#x,y,z
    rotation = R.from_matrix(rot_matrix)
    return rotation.as_quat()#返回一个四元数

# GetCamBodyPose，输入的参数应该都是np.array[]
def get_cam_body_pose(i_v1, i_v2, i_h1, i_h2, i_pos,detect):
    body_pose = {"position": None, "rotation": None}
    # 检查身体关节是否被追踪
    if not detect:
        return body_pose

    # 以下是向量运算和旋转操作的模拟，您需要根据实际情况进行调整
    # 例如，v_up 可以用NumPy数组来表示
    v_up = i_v2-i_v1
    v_up = np.array([v_up[0], v_up[1], -v_up[2]])
    v_up = v_up / np.linalg.norm(v_up)  # 归一化

    vRgt = i_h2-i_h1
    vRgt = np.array([vRgt[0], vRgt[1], -vRgt[2]])
    vRgt = vRgt / np.linalg.norm(vRgt)  # 归一化

    v_fwd = np.cross(vRgt, v_up)
    v_fwd = v_fwd / np.linalg.norm(v_fwd)  # 归一化

    # 根据v_fwd和v_up创建旋转四元数
    # 创建表示从前方向到上方向旋转的四元数
    # scipy的Rotation模块需要额外的一步来处理输入数据
    qrot = look_rotation(vRgt, v_up, v_fwd)

    qrot = R.from_quat(qrot)
    # 将四元数转换为欧拉角
    vRot = qrot.as_euler('xyz',degrees=True)  # 当前角度制，如果需要弧度制，可以去掉degrees=True
    v_rot = np.array([vRot[0], -vRot[1], -vRot[2]])
    # 将调整后的欧拉角转换为四元数
    qRot = R.from_euler('xyz', v_rot,degrees=True)
    qRot = initialUserRot * qRot
    qRot=qRot.as_quat()
    # 更新body_pose
    body_pose["position"] = i_pos
    body_pose["rotation"] = qRot
    return body_pose

def setTRS(position,rotation):
    # 将旋转四元数转换为旋转矩阵
    rotation_matrix = R.from_quat(rotation).as_matrix()
    # 创建平移矩阵
    translation_matrix = np.eye(4)
    translation_matrix[:3, 3] = position
    translation_matrix[:3, :3] = rotation_matrix
    return translation_matrix

def GetEstCameraPose(v_pelvis, v_neck, v_elbow_left, v_elbow_right, v_knee_left, v_knee_right,detect):
    bodyPoseR1 = get_cam_body_pose(v_pelvis,v_neck,v_elbow_left,v_elbow_right,v_neck,detect)
    matRefUser1 = setTRS(bodyPoseR1['position'],bodyPoseR1['rotation'])

    bodyPoseR2 = get_cam_body_pose(v_pelvis, v_neck, v_knee_left, v_knee_right, v_pelvis,detect)
    matRefUser2 = setTRS(bodyPoseR2['position'], bodyPoseR2['rotation'])
    return matRefUser1, matRefUser2#返回上肢和下肢

# 异常处理：删除矩阵中任一元素小于0.001的矩阵
def remove_matrices_with_small_elements(matrix_list):
    filtered_matrices = []
    for matrix in matrix_list:
        if not np.any(matrix.__abs__()  < 0.001):
            filtered_matrices.append(matrix)
    return filtered_matrices


class MyWindow(QtWidgets.QMainWindow):
    sin = QtCore.Signal(str)

    def __init__(self):
        # super()允许调用父类的属性
        super().__init__()
        self.init_ui()
        self.disp = DisplayBody(draw3d=True)
        # 定时器，用于控制视频帧率
        self.timer_camera = QtCore.QTimer()
        # 到时， 回调self.show_camera
        self.timer_camera.timeout.connect(self.show_camera)

        self.model1 = MediaPipeBody(static_image_mode=False, model_complexity=1)
        self.model2 = MediaPipeBody(static_image_mode=False, model_complexity=1)
        self.stop1.clicked.connect(self.stop)
        self.warn.clicked.connect(self.warning)
        # 要处理的视频帧图片队列，目前就放1帧图片
        self.frameToAnalyze1 = []
        self.frameToAnalyze2 = []

        self.sin.connect(self.show_text)

        # 启动处理视频帧独立线程
        Thread(target=self.frameAnalyzeThreadFunc, daemon=True).start()
        self.msg_history = list()

    def show_text(self,message):
        user_password_json = json.loads(message)

        final_rotation_matrix = user_password_json.get("Final_Rotation_Matrix", [])

        lines = final_rotation_matrix.strip()[2:-2].split("\n")

        matrix = []
        for line in lines:
            # 使用正则表达式找出所有的数字
            numbers = re.findall(r"[-+]?\d*\.\d+|\d+", line)
            # 将字符串数字转换为浮点数并添加到矩阵中
            vector = [float(number) for number in numbers]
            matrix.append(vector)
        # for vector in matrix:
        #     print(vector)

        first_vector = matrix[0]
        second_vector = matrix[1]
        third_vector = matrix[2]

        self.msg_history.append("标定成功！")
        self.msg_history.append("最终位置矩阵:")
        self.msg_history.append(user_password_json.get("Final_Position_Matrix"))

        self.msg_history.append("最终旋转矩阵:")
        self.msg_history.append("["+str(first_vector))
        self.msg_history.append(str(second_vector))
        self.msg_history.append(str(third_vector)+"]")

        print(user_password_json.get("Final_Position_Matrix"))
        print(user_password_json.get("Final_Rotation_Matrix"))

        font = QFont("Arial", 22)  # 参数为字体类型和字体大小
        font.setBold(True)  # 设置字体为加粗
        self.textlog.setFont(font)
        self.textlog.setText("<br>".join(self.msg_history))

    def init_ui(self):
        self.setFixedSize(1400, 800)

        # 中心widget
        CentralWidget = QtWidgets.QWidget(self)
        self.setCentralWidget(CentralWidget)

        self.label1 = QtWidgets.QLabel(self)
        self.label1.setText("基于人体姿态估计的双相机外参标定系统")
        self.label1.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label1.setStyleSheet("font-size: 24px; font-weight: bold;")

        # 主layout (上下布局)
        mainlayout = QtWidgets.QVBoxLayout(CentralWidget)

        # 两个视频框的layout
        toplayout = QtWidgets.QHBoxLayout()
        self.left_video = QtWidgets.QLabel(self)
        self.right_video = QtWidgets.QLabel(self)
        self.left_video.setMinimumSize(640, 360)
        self.right_video.setMinimumSize(640, 360)
        self.left_video.setStyleSheet('border:1px solid #D7E2F9;')
        self.right_video.setStyleSheet('border:1px solid #D7E2F9;')
        toplayout.addWidget(self.left_video)
        toplayout.addWidget(self.right_video)
        mainlayout.addWidget(self.label1)
        mainlayout.addLayout(toplayout)

        # 下面的文字显示框
        self.groupbox = QtWidgets.QGroupBox(self)

        bottomlayout = QtWidgets.QHBoxLayout(self.groupbox)
        self.textlog = QtWidgets.QTextBrowser()
        bottomlayout.addWidget(self.textlog)

        mainlayout.addWidget(self.groupbox)

        # 按钮的垂直布局
        btnlayout = QtWidgets.QVBoxLayout()
        self.start = QtWidgets.QPushButton("✨开始标定")
        self.start.setStyleSheet("font-size: 22px; font-family: Arial; font-weight: bold;color:#FFFFFF;background-color:#2D6EF0;")
        self.start.setFixedWidth(200)  # 设置按钮宽度为 200 像素
        self.start.setFixedHeight(60)  # 设置按钮宽度为 200 像素
        self.warn = QtWidgets.QPushButton("📜注意事项")
        self.warn.setFixedWidth(200)  # 设置按钮宽度为 200 像素
        self.warn.setFixedHeight(60)  # 设置按钮宽度为 200 像素
        self.warn.setStyleSheet("font-size: 22px; font-family: Arial; font-weight: bold;color:#FFFFFF;background-color:#2D6EF0;")
        self.stop1 = QtWidgets.QPushButton("🚩关闭相机！")
        self.stop1.setFixedWidth(200)  # 设置按钮宽度为 200 像素
        self.stop1.setFixedHeight(60)  # 设置按钮宽度为 200 像素
        self.stop1.setStyleSheet("font-size: 22px; font-family: Arial; font-weight: bold;color:#FFFFFF;background-color:#2D6EF0;")

        self.output = QtWidgets.QPushButton("🏁导出结果~")
        self.output.setFixedWidth(200)  # 设置按钮宽度为 200 像素
        self.output.setFixedHeight(60)  # 设置按钮宽度为 200 像素
        self.output.setStyleSheet("font-size: 22px; font-family: Arial; font-weight: bold;color:#FFFFFF;background-color:#2D6EF0;")

        self.about = QtWidgets.QPushButton("🧊关于版权!")
        self.about.setFixedWidth(200)  # 设置按钮宽度为 200 像素
        self.about.setFixedHeight(60)  # 设置按钮宽度为 200 像素
        self.about.setStyleSheet("font-size: 22px; font-family: Arial; font-weight: bold; color:#FFFFFF; background-color:#2D6EF0;")

        btnlayout.addWidget(self.start)
        btnlayout.addWidget(self.warn)
        btnlayout.addWidget(self.stop1)
        btnlayout.addWidget(self.output)
        btnlayout.addWidget(self.about)

        bottomlayout.addLayout(btnlayout)

        self.start.clicked.connect(self.startCam)
        self.output.clicked.connect(self.saveText)
        self.about.clicked.connect(self.about_right)
    def saveText(self):
        text = self.textlog.toPlainText()
        with open("output.txt", "w", encoding="utf-8") as file:
            file.write(text)

    def startCam(self):
        self.cap = cv2.VideoCapture(0,cv2.CAP_DSHOW)
        self.cap2 = cv2.VideoCapture(1,cv2.CAP_DSHOW)
        if not self.cap.isOpened():
            self.textlog.setText("摄像头1打开失败")
            return()
        if not self.cap2.isOpened():
            self.textlog.setText("摄像头2打开失败")
            return()
        if self.timer_camera.isActive() == False: #定时器未启动
            self.timer_camera.start(30)

        self.start_time = QTime.currentTime()
    def show_camera(self):
        ret, frame = self.cap.read()  # 从视频流中读取
        if not ret:
            return
        ret2, frame2 = self.cap2.read()  # 从视频流中读取
        if not ret2:
            return
        # 把读到的16:10帧的大小重新设置
        frame = cv2.resize(frame, (640, 360))
        frame2 = cv2.resize(frame2, (640, 360))
        # 视频色彩转换回RGB，OpenCV images as BGR
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2RGB)

        # 如果当前没有处理任务
        if not self.frameToAnalyze1:
            self.frameToAnalyze1.append(frame)
        # 如果当前没有处理任务
        if not self.frameToAnalyze2:
            self.frameToAnalyze2.append(frame2)

    def frameAnalyzeThreadFunc(self):

        estCamPos = np.array([0.0, 0.0, 0.0])
        estCamRot = R.identity().as_quat()
        self.saved_cam_pos = []
        self.saved_cam_rot = []
        srcCameraMatrix = np.identity(4)

        while True:
            if not self.frameToAnalyze1 and not self.frameToAnalyze2:
                time.sleep(0.01)
                continue

            frame = self.frameToAnalyze1.pop(0)
            frame2 = self.frameToAnalyze2.pop(0)
            results = self.model1.forward(frame)
            results2 = self.model2.forward(frame2)
            
            if results['detect'] and results2['detect'] == True:
                # 颈部由左肩11与右肩12取中间值得到
                v_neck = (results['joint'][11] + results['joint'][12]) / 2
                # 骨盆由左髋23与右髋24取中间值得到
                v_pelvis = (results['joint'][23] + results['joint'][24]) / 2
                v_elbow_left = results['joint'][13]  # 左肘
                v_elbow_right = results['joint'][14]  # 右肘
                v_knee_left = results['joint'][25]  # 左膝
                v_knee_right = results['joint'][26]  # 右膝
                detect = results['detect']
                # 得到一个上肢计算参数一个下肢计算参数
                matRefUser1, matRefUser2 = GetEstCameraPose(v_pelvis, v_neck, v_elbow_left, v_elbow_right, v_knee_left,
                                                            v_knee_right, detect)
                # 颈部由左肩11与右肩12取中间值得到
                v_neck2 = (results2['joint'][11] + results2['joint'][12]) / 2
                # 骨盆由左髋23与右髋24取中间值得到
                v_pelvis2 = (results2['joint'][23] + results2['joint'][24]) / 2
                v_elbow_left2 = results2['joint'][13]  # 左肘
                v_elbow_right2 = results2['joint'][14]  # 右肘
                v_knee_left2 = results2['joint'][25]  # 左膝
                v_knee_right2 = results2['joint'][26]  # 右膝
                detect2 = results2['detect']
                matRefUser21, matRefUser22 = GetEstCameraPose(v_pelvis2, v_neck2, v_elbow_left2, v_elbow_right2,
                                                              v_knee_left2, v_knee_right2, detect2)
                # 转置
                matRefUser21_inv = np.linalg.inv(matRefUser21)
                matRefUser22_inv = np.linalg.inv(matRefUser22)
                # 上半身信息
                dstCamMatrix_up = srcCameraMatrix @ matRefUser1 @ matRefUser21_inv
                # 上半身旋转矩阵
                estCamRot1 = dstCamMatrix_up[:3, :3]
                estCamRot1 = Rotation.from_matrix(estCamRot1).as_quat()  # 转成四元数
                estCamRot1_norm = np.linalg.norm(estCamRot1)  # 单位四元数
                estCamRot1 = estCamRot1 / estCamRot1_norm
                # 上半身平移矩阵
                estCamPos1 = dstCamMatrix_up[:3, -1]
                # 下半身信息
                dstCamMatrix_low = srcCameraMatrix @ matRefUser2 @ matRefUser22_inv
                # 下半身旋转矩阵
                estCamRot2 = dstCamMatrix_low[:3, :3]
                estCamRot2 = Rotation.from_matrix(estCamRot2).as_quat()  # 转成四元数
                estCamRot2_norm = np.linalg.norm(estCamRot2)  # 单位四元数
                estCamRot2 = estCamRot2 / estCamRot2_norm
                # 下半身平移矩阵
                estCamPos2 = dstCamMatrix_low[:3, -1]
                # 线性插值——平移矩阵
                self.estCamPos = linear_interpolation(estCamPos1, estCamPos2, 0.5)
                # 球面插值——旋转矩阵(四元数)
                estCamRot = geometric_slerp(estCamRot1, estCamRot2, 0.5)
                # 创建一个旋转对象
                rotation = Rotation.from_quat(estCamRot)
                # 使用旋转矩阵表示
                self.estCamRot_matrix = rotation.as_matrix()
                print("位置矩阵")
                print(self.estCamPos)
                print("旋转矩阵")
                print(self.estCamRot_matrix)
                print("==================================")
                # 记录每帧的位置矩阵和旋转矩阵
                self.saved_cam_pos.append(self.estCamPos)
                self.saved_cam_rot.append(self.estCamRot_matrix)

            img = self.disp.draw2d(frame.copy(), results)
            img2 = self.disp.draw2d(frame2.copy(), results2)

            # self.disp.vis.update_geometry(None)  # update_geometry通知 vis相关的几何已经被更新。
            # self.disp.vis.poll_events()  # 可视化器渲染新的一帧通过调用poll_events和update_renderer来实现。
            # self.disp.vis.update_renderer()

            qImage = QtGui.QImage(img.data, img.shape[1], img.shape[0],QtGui.QImage.Format_RGB888)  # 变成QImage形式
            qImage2 = QtGui.QImage(img2.data, img2.shape[1], img2.shape[0], QtGui.QImage.Format_RGB888)  # 变成QImage形式
            self.left_video.setPixmap(QtGui.QPixmap.fromImage(qImage))  # 往显示Label里 显示QImage
            self.right_video.setPixmap(QtGui.QPixmap.fromImage(qImage2))
            time.sleep(0.04)

            self.end_time = QTime.currentTime()
            time_diff = self.start_time.msecsTo(self.end_time)
            if time_diff >= 15000:
                break

        self.model1.pipe.close()
        self.model2.pipe.close()
        self.cap.release()
        self.cap2.release()
        self.timer_camera.stop()  # 关闭定时器
        self.left_video.clear()  # 清空视频显示区域
        self.right_video.clear()  # 清空视频显示区域

        self.saved_cam_pos = remove_matrices_with_small_elements(self.saved_cam_pos)
        self.saved_cam_rot = remove_matrices_with_small_elements(self.saved_cam_rot)

        # 取平均值得到最终的位置矩阵和旋转矩阵
        self.avg_position = np.mean(self.saved_cam_pos, axis=0)
        self.avg_rotation = np.mean(self.saved_cam_rot, axis=0)

        # 输出最终的位置矩阵和旋转矩阵
        self.sin.emit(json.dumps({"Final_Position_Matrix":  str(self.avg_position), "Final_Rotation_Matrix": str(self.avg_rotation)}))

    def stop(self):
        self.timer_camera.stop()  # 关闭定时器
        self.cap.release()
        self.cap2.release()
        self.left_video.clear()  # 清空视频显示区域
        self.right_video.clear()  # 清空视频显示区域

    def warning(self):
        self.sub = sub_win()
        self.sub.window.show()
    def about_right(self):
        self.sub1 = sub_win_about()
        self.sub1.window.show()
class sub_win(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.ui_file = QFile('warning.ui')
        self.ui_file.open(QFile.ReadOnly)
        loader = QUiLoader()
        self.window = loader.load(self.ui_file)

class sub_win_about(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.ui_file = QFile('about.ui')
        self.ui_file.open(QFile.ReadOnly)
        loader = QUiLoader()
        self.window = loader.load(self.ui_file)


if __name__ == "__main__":

    app = QtWidgets.QApplication(sys.argv)
    apply_stylesheet(app, theme='dark_blue.xml')
    w = MyWindow()
    w.show()
    app.exec()
