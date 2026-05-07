import cv2
import time

# 设置相机编号，0表示第一个相机，1表示第二个相机，以此类推
camera_ids = [0, 1]

# 设置视频文件保存路径
output_paths = ["F:/2024.3.3new/camera_0_output.mp4", "F:/2024.3.3new/camera_1_output.mp4"]

# 设置视频捕捉对象列表
cap_list = [cv2.VideoCapture(cam_id) for cam_id in camera_ids]

# 获取视频的宽度和高度
width = int(cap_list[0].get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap_list[0].get(cv2.CAP_PROP_FRAME_HEIGHT))

# 设置视频写入对象列表
writer_list = [cv2.VideoWriter(output_path, cv2.VideoWriter_fourcc(*'mp4v'), 20, (width, height)) for output_path in output_paths]

# 设置运行时间（秒）
run_time = 10
start_time = time.time()

try:
    while True:
        for i, cap in enumerate(cap_list):
            ret, frame = cap.read()
            if not ret:
                print(f"Error reading frame from camera {i}")
                break

            # 在这里可以添加任何你需要的处理步骤，比如图像处理或分析

            # 保存视频帧
            writer_list[i].write(frame)

        # 检查运行时间是否超过指定时间
        if time.time() - start_time > run_time:
            break

except KeyboardInterrupt:
    pass

finally:
    # 释放资源
    for cap in cap_list:
        cap.release()

    for writer in writer_list:
        writer.release()

    print("Video capture ended.")
