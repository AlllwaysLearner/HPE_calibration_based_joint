import cv2
import sys
import time
from utils.utils_display import DisplayBody
from utils.utils_mediapipe import MediaPipeBody

if __name__ == "__main__":

    # mediapipe
    pipe = MediaPipeBody(static_image_mode=False, model_complexity=1)
    pipe2 = MediaPipeBody(static_image_mode=False, model_complexity=1)
    disp = DisplayBody(draw3d=True)
    # 读取视频
    videoLeftUp = cv2.VideoCapture(0)
    videoRightUp = cv2.VideoCapture(1)

    # 视频循环
    while videoLeftUp.isOpened() and videoRightUp.isOpened():
        ret, imgLeft = videoLeftUp.read()
        ret2, imgRight = videoRightUp.read()
        if not ret and not ret2:
            break
        # 图像翻转缩小处理
        imgLeft = cv2.flip(imgLeft, 1)
        imgLeft = cv2.resize(imgLeft, None, fx=0.5, fy=0.5)
        # 图像翻转缩小处理
        imgRight = cv2.flip(imgRight, 1)
        imgRight = cv2.resize(imgRight, None, fx=0.5, fy=0.5)
        # 为了提高性能,送入pipe_model前先只读
        imgLeft.flags.writeable = False
        imgRight.flags.writeable = False
        # 处理图片并提取keypoint
        param = pipe.forward(imgLeft)
        param2 = pipe2.forward(imgRight)
        # 开启图片写入
        imgLeft.flags.writeable = True
        imgRight.flags.writeable = True

        print(param['joint'])
        print(param2['joint'])

        cv2.imshow('img1 display', disp.draw2d_(imgLeft.copy(), param))# 普通的关节骨架显示
        cv2.imshow('img2 display', disp.draw2d_(imgRight.copy(), param2))  # 加入背景虚化的骨架显示
        # disp.draw3d(param)# 只有骨架显示
        disp.vis.update_geometry(None)  # update_geometry通知 vis相关的几何已经被更新。
        disp.vis.poll_events()  # 可视化器渲染新的一帧通过调用poll_events和update_renderer来实现。
        disp.vis.update_renderer()

        key = cv2.waitKey(1)
        if key == 27:
            break
    pipe.pipe.close()
    videoLeftUp.release()
    videoRightUp.release()
