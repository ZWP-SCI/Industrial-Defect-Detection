
import cv2
import numpy as np


def smooth_anomaly_map(anomaly_map, kernel_size=5):
    """
    对异常热力图进行高斯平滑。

    anomaly_map: PatchCore 输出的异常热力图
    kernel_size: 高斯滤波核大小，必须是奇数
    """
    anomaly_map = np.asarray(anomaly_map, dtype=np.float32)

    if kernel_size < 1 or kernel_size % 2 == 0:
        raise ValueError("kernel_size 必须是正奇数")

    return cv2.GaussianBlur(
        anomaly_map,
        (kernel_size, kernel_size),
        0
    )


def generate_binary_mask(anomaly_map, threshold=0.5):
    """
    根据像素级阈值生成二值缺陷掩码。
    """
    anomaly_map = np.asarray(anomaly_map, dtype=np.float32)

    mask = (anomaly_map >= threshold).astype(np.uint8)

    return mask


def remove_small_regions(mask, min_area=20):
    """
    删除面积较小的连通区域，过滤零散噪点。
    """
    mask = np.asarray(mask, dtype=np.uint8)

    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(
        mask,
        connectivity=8
    )

    result = np.zeros_like(mask)

    for i in range(1, num_labels):
        area = stats[i, cv2.CC_STAT_AREA]

        if area >= min_area:
            result[labels == i] = 1

    return result


def process_anomaly_map(
    anomaly_map,
    smooth_kernel=5,
    pixel_threshold=0.5,
    min_area=20
):
    """
    完整热力图后处理流程：
    1. 高斯平滑
    2. 阈值二值化
    3. 删除小面积噪点
    """

    smooth_map = smooth_anomaly_map(
        anomaly_map,
        smooth_kernel
    )

    mask = generate_binary_mask(
        smooth_map,
        pixel_threshold
    )

    mask = remove_small_regions(
        mask,
        min_area
    )

    return smooth_map, mask
