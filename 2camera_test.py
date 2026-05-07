import cv2

# 初始化两个摄像头
cap1 = cv2.VideoCapture(0)  # 第一个摄像头
# cap2 = cv2.VideoCapture(1)  # 第二个摄像头

while True:
    # 从第一个摄像头捕获画面
    ret1, frame1 = cap1.read()
    # 从第二个摄像头捕获画面
    # ret2, frame2 = cap2.read()

    # if ret1 and ret2:
    if ret1:
        # 显示两个摄像头的画面
        cv2.imshow('Camera 1', frame1)
        # cv2.imshow('Camera 2', frame2)

        # 按下 'q' 键退出循环
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    else:
        break

# 释放摄像头资源
cap1.release()
# cap2.release()
cv2.destroyAllWindows()
