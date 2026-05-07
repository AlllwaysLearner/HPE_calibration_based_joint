# 人体关节点辅助相机标定
基于人体关节特征的相机标定 demo 代码，通过提取人体关键关节的视觉信息，完成相机参数（内参/外参）的标定计算，适用于需结合人体姿态的计算机视觉场景。

## 功能特点
- 基于人体关节点的特征提取与匹配
- 轻量化的相机标定核心逻辑实现
- 可快速验证关节点辅助标定的可行性

## 环境依赖
- Python 3.7+
- OpenCV (cv2)
- NumPy
- （可选）MediaPipe（若涉及关节点检测）

安装依赖：
```bash
pip install opencv-python numpy mediapipe


运行：
python camera_calibration_joints.py
