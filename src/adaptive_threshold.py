import numpy as np


def calculate_threshold(
    normal_scores,
    percentile=99
):

    normal_scores = np.asarray(
        normal_scores
    )

    threshold = np.percentile(
        normal_scores,
        percentile
    )

    return float(threshold)


def predict_by_threshold(
    score,
    threshold
):

    if score > threshold:
        return "异常"

    return "正常"