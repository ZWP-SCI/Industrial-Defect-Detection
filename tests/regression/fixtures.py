from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

BOTTLE_TEST_DIR = ROOT / "datasets" / "MVTecAD" / "bottle" / "test"

FIXTURE_IMAGES = [
    ("good", "000.png"),
    ("good", "001.png"),
    ("good", "002.png"),
    ("broken_large", "000.png"),
    ("broken_large", "001.png"),
    ("broken_large", "002.png"),
    ("broken_small", "000.png"),
    ("broken_small", "001.png"),
    ("broken_small", "002.png"),
    ("contamination", "000.png"),
    ("contamination", "001.png"),
    ("contamination", "002.png"),
]

MANUAL_THRESHOLD_FOR_BASELINE = 0.5


def get_fixture_paths():
    paths = []
    for sub_dir, filename in FIXTURE_IMAGES:
        path = BOTTLE_TEST_DIR / sub_dir / filename
        assert path.is_file(), f"基线图集缺失：{path}"
        paths.append(path)
    return paths