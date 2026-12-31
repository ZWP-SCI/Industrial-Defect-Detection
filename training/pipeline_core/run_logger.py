import logging
import sys
from datetime import datetime
from pathlib import Path

from training.pipeline_core import paths


class RunLogger:
    def __init__(self, category, experiment=None):
        paths.logs_dir(category, experiment).mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = paths.logs_dir(category, experiment) / f"pipeline_{timestamp}.log"

        self.logger = logging.getLogger(f"pipeline.{category}.{timestamp}")
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False
        self.logger.handlers.clear()

        formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)

        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)

        self.log_file = log_file
        self.logger.info("管线日志：%s", log_file)

    def info(self, message):
        self.logger.info(message)

    def error(self, message):
        self.logger.error(message)

    def stage_start(self, stage):
        self.logger.info("【阶段开始】%s", stage)

    def stage_end(self, stage, elapsed_seconds, artifacts=None):
        if artifacts:
            self.logger.info(
                "【阶段成功】%s，耗时 %.1f 秒，产物：%s",
                stage, elapsed_seconds, artifacts,
            )
        else:
            self.logger.info("【阶段成功】%s，耗时 %.1f 秒", stage, elapsed_seconds)

    def stage_fail(self, stage, reason):
        self.logger.error("【阶段失败】%s：%s", stage, reason)