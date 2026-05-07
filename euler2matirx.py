import numpy as np
from math import cos, sin, radians

# 定义欧拉角（假设按照 ZYX 顺序）
rotation = {
    "x": 3.839359998703003,
    "y": 40.23171615600586,
    "z": 12.298095703125
}
#z轴需要360-z

# 将角度转换为弧度
x_angle = radians(rotation["x"])
y_angle = radians(rotation["y"])
z_angle = radians(rotation["z"])

# 计算旋转矩阵
Rx = np.array([[1, 0, 0],
               [0, cos(x_angle), -sin(x_angle)],
               [0, sin(x_angle), cos(x_angle)]])
Ry = np.array([[cos(y_angle), 0, sin(y_angle)],
               [0, 1, 0],
               [-sin(y_angle), 0, cos(y_angle)]])
Rz = np.array([[cos(z_angle), -sin(z_angle), 0],
               [sin(z_angle), cos(z_angle), 0],
               [0, 0, 1]])

# 将旋转矩阵相乘得到最终的旋转矩阵
rotation_matrix = Rz @ Ry @ Rx
rotation_matrix =np.transpose(rotation_matrix)
print(rotation_matrix)
