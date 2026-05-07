import numpy as np

# 定义旋转角度（弧度）
angle = np.pi / 4

# 定义旋转矩阵
rotation_matrix = np.array([[ 0.43285162 , 0.45693194, -0.77707958],
 [-0.69671518 , 0.71657601,  0.03326836],
 [ 0.57203796 , 0.52700288 , 0.6285225 ]])

# 求逆矩阵
inverse_matrix = np.linalg.inv(rotation_matrix)

print("旋转矩阵的逆矩阵：")
print(inverse_matrix)