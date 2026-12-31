
import cv2
import numpy as np

from postprocess import process_anomaly_map


# 模拟一张异常热力图
anomaly_map = np.random.rand(256, 256).astype(np.float32)

# 人为添加一个明显的异常区域
anomaly_map[80:150, 90:160] = 0.9

# 后处理
smooth_map, mask = process_anomaly_map(
    anomaly_map,
    smooth_kernel=5,
    pixel_threshold=0.5,
    min_area=20
)

# 保存结果
cv2.imwrite(
    "smooth_map.png",
    (smooth_map * 255).clip(0, 255).astype(np.uint8)
)

cv2.imwrite(
    "defect_mask.png",
    mask * 255
)

print("后处理测试完成！")
print("热力图尺寸：", smooth_map.shape)
print("掩码尺寸：", mask.shape)
print("异常像素数量：", np.sum(mask))
