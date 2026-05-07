#该文件给视频变换速度
import cv2

# 打开视频文件
video = cv2.VideoCapture(r"E:\视频\2024组会.mp4")

# 获取视频的帧率和尺寸
fps = video.get(cv2.CAP_PROP_FPS)
width = int(video.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(video.get(cv2.CAP_PROP_FRAME_HEIGHT))

# 创建输出视频文件
output = cv2.VideoWriter(r"E:\视频\2024组会1.mp4", cv2.VideoWriter_fourcc(*'mp4v'), fps * 5, (width, height))

# 逐帧读取并写入输出视频
while True:
    ret, frame = video.read()
    if not ret:
        break

    # 快进5倍速
    for _ in range(5):
        output.write(frame)

# 释放资源
video.release()
output.release()
cv2.destroyAllWindows()