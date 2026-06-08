from __future__ import annotations

import re
from statistics import mean
from typing import Iterable

from src.schemas.outputs import EvalRunRecord


def normalize_text(text: str) -> list[str]:
    cleaned = re.sub(r"[^\w\s']", " ", text.lower())
    return [token for token in cleaned.split() if token]


def word_error_rate(reference: str, hypothesis: str) -> float:
    ref_tokens = normalize_text(reference)
    hyp_tokens = normalize_text(hypothesis)

    if not ref_tokens:
        return 0.0 if not hyp_tokens else 1.0

    rows = len(ref_tokens) + 1
    cols = len(hyp_tokens) + 1
    distances = [[0] * cols for _ in range(rows)]

    for row in range(rows):
        distances[row][0] = row
    for col in range(cols):
        distances[0][col] = col

    for row in range(1, rows):
        for col in range(1, cols):
            substitution_cost = 0 if ref_tokens[row - 1] == hyp_tokens[col - 1] else 1
            distances[row][col] = min(
                distances[row - 1][col] + 1,
                distances[row][col - 1] + 1,
                distances[row - 1][col - 1] + substitution_cost,
            )

    return distances[-1][-1] / len(ref_tokens)


def average(values: Iterable[float]) -> float:
    values = list(values)
    return mean(values) if values else 0.0


def summarize_runs(records: list[EvalRunRecord]) -> dict[str, float]:
    success_records = [record for record in records if record.status == "success"]
    return {
        "total_runs": float(len(records)),
        "successful_runs": float(len(success_records)),
        "success_rate": (len(success_records) / len(records)) if records else 0.0,
        "avg_total_latency_sec": average(
            record.total_latency_sec for record in success_records
        ),
        "avg_asr_latency_sec": average(record.asr.latency_sec for record in success_records),
        "avg_llm_first_token_sec": average(
            record.llm.first_token_sec for record in success_records
        ),
        "avg_llm_full_response_sec": average(
            record.llm.full_response_sec for record in success_records
        ),
        "avg_tts_latency_sec": average(record.tts.latency_sec for record in success_records),
    }
