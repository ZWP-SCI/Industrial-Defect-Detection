import matplotlib.pyplot as plt
from PIL import Image
import os

root = r"D:\Industrial-Defect-Detection\datasets\MVTecAD"

image_paths = [
    os.path.join(root, r"bottle\train\good\000.png"),
    os.path.join(root, r"bottle\test\good\000.png"),
]

plt.figure(figsize=(10, 5))

for i, path in enumerate(image_paths):

    image = Image.open(path)

    plt.subplot(1, 2, i + 1)
    plt.imshow(image)
    plt.axis("off")

plt.tight_layout()
plt.show()