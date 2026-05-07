from scipy.spatial.transform import Rotation

# 给定旋转矩阵
rotation_matrix = [[0.17316, 0.26665, 0.94811],
                   [-0.26060, 0.94075, -0.21698],
                   [-0.94979, -0.20951, 0.23239]]

# 使用 Rotation.from_matrix 将旋转矩阵转换为四元数
rotation_quaternion = Rotation.from_matrix(rotation_matrix).as_quat()

# 打印结果
print("四元数表示：")
print(rotation_quaternion)
