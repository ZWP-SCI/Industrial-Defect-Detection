TRAINABLE_CATEGORIES = ("capsule", "metal_nut")
SUPPORTED_CATEGORIES = ("bottle", "capsule", "metal_nut")

TRAIN_SEED = 42
TRAIN_RATIO = 0.8
PERCENTILES = (95, 97, 98, 99)
SELECTED_RULE = "P99"

BACKBONE = "wide_resnet50_2"
LAYERS = ["layer2", "layer3"]
PRE_TRAINED = True
CORESET_SAMPLING_RATIO = 0.1
NUM_NEIGHBORS = 9
MAX_EPOCHS = 1
BATCH_SIZE = 16

MIN_FREE_DISK_BYTES = 2 * 1024 ** 3

EXPECTED_COUNTS = {
    "capsule": {
        "train_good": 219,
        "test_good": 23,
        "test_defects": 109,
        "ground_truth": 109,
    },
    "metal_nut": {
        "train_good": 220,
        "test_good": 22,
        "test_defects": 93,
        "ground_truth": 93,
    },
}

STAGE_ORDER = ("split", "train", "calibrate", "evaluate", "register")