from __future__ import annotations

from pathlib import Path

from src.eval.metrics import summarize_runs
from src.schemas.outputs import EvalRunRecord


def write_benchmark_report(output_path: Path, records: list[EvalRunRecord]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if not records:
        output_path.write_text("# Benchmark Report\n\nNo runs recorded yet.\n", encoding="utf-8")
        return

    summary = summarize_runs(records)
    latest = records[-1]

    report = "\n".join(
        [
            "# Benchmark Report",
            "",
            "## Summary",
            f"- Total runs: {int(summary['total_runs'])}",
            f"- Successful runs: {int(summary['successful_runs'])}",
            f"- Success rate: {summary['success_rate']:.2%}",
            f"- Avg total latency: {summary['avg_total_latency_sec']:.3f}s",
            f"- Avg ASR latency: {summary['avg_asr_latency_sec']:.3f}s",
            f"- Avg LLM first token: {summary['avg_llm_first_token_sec']:.3f}s",
            f"- Avg LLM full response: {summary['avg_llm_full_response_sec']:.3f}s",
            f"- Avg TTS latency: {summary['avg_tts_latency_sec']:.3f}s",
            "",
            "## Latest Run",
            f"- Run ID: {latest.run_id}",
            f"- Timestamp: {latest.timestamp.isoformat()}",
            f"- Mode: {latest.mode}",
            f"- Scenario: {latest.scenario_id}",
            f"- Audio input: {latest.audio_input}",
            f"- ASR transcript: {latest.asr.final_transcript}",
            f"- LLM reply: {latest.llm.ai_reply}",
            f"- TTS chunks: {latest.tts.chunk_count}",
            f"- Status: {latest.status}",
        ]
    )
    output_path.write_text(report + "\n", encoding="utf-8")
