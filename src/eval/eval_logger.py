from __future__ import annotations

import json
import logging
from pathlib import Path

from src.schemas.outputs import EvalRunRecord


class EvaluationLogger:
    def __init__(self, output_path: Path) -> None:
        self.output_path = output_path
        self.logger = logging.getLogger(self.__class__.__name__)

    def append(self, record: EvalRunRecord) -> None:
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        with self.output_path.open("a", encoding="utf-8") as handle:
            handle.write(record.model_dump_json())
            handle.write("\n")

    def read_all(self) -> list[EvalRunRecord]:
        if not self.output_path.exists():
            return []

        records: list[EvalRunRecord] = []
        with self.output_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    payload = json.loads(line)
                    records.append(EvalRunRecord.model_validate(payload))
                except Exception as exc:  # pragma: no cover
                    self.logger.warning("Skipping invalid eval log line: %s", exc)
        return records
