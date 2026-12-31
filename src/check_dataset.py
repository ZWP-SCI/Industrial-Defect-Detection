import os

ROOT = "D:\Industrial-Defect-Detection\datasets\MVTecAD"

categories = [
    "bottle",
    "capsule",
    "metal_nut"
]

for category in categories:

    category_path = os.path.join(
        ROOT, category
    )

    train_path = os.path.join(
        category_path, "train", "good"
    )

    test_path = os.path.join(
        category_path, "test"
    )

    print("\n产品类别:", category)

    if not os.path.exists(train_path):
        print("训练目录不存在")
        continue

    train_images = [
        f for f in os.listdir(train_path)
        if f.lower().endswith((".png", ".jpg", ".jpeg"))
    ]

    print("正常训练图片:", len(train_images))

    for defect_type in os.listdir(test_path):

        defect_path = os.path.join(
            test_path, defect_type
        )

        if os.path.isdir(defect_path):

            images = [
                f for f in os.listdir(defect_path)
                if f.lower().endswith((".png", ".jpg", ".jpeg"))
            ]

            print(defect_type, len(images))