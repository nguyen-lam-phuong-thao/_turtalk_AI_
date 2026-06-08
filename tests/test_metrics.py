from datetime import datetime, timezone

from src.eval.metrics import summarize_runs, word_error_rate
from src.schemas.outputs import ASREvalSummary, EvalRunRecord, LLMEvalSummary, TTSEvalSummary


def test_word_error_rate_exact_match() -> None:
    assert word_error_rate("i want coffee", "i want coffee") == 0.0


def test_word_error_rate_non_zero() -> None:
    assert word_error_rate("i want coffee", "i want tea") > 0.0


def test_summarize_runs() -> None:
    records = [
        EvalRunRecord(
            run_id="run_1",
            timestamp=datetime.now(timezone.utc),
            mode="file",
            scenario_id="coffee_shop_drink",
            audio_input="samples/student_01.wav",
            asr=ASREvalSummary(
                final_transcript="i want coffee",
                partial_transcripts=["i want"],
                wer=0.0,
                latency_sec=0.5,
            ),
            llm=LLMEvalSummary(
                provider="openai_compatible",
                model="gpt-4.1-mini",
                first_token_sec=0.3,
                full_response_sec=1.2,
                json_valid=True,
                ai_reply="What size would you like?",
                detected_entities=["coffee"],
                feedback="Good choice.",
            ),
            tts=TTSEvalSummary(
                model="en_US-lessac-medium",
                chunk_count=1,
                audio_files=["reply_001.wav"],
                latency_sec=0.4,
            ),
            total_latency_sec=2.1,
            status="success",
        )
    ]

    summary = summarize_runs(records)
    assert summary["total_runs"] == 1.0
    assert summary["success_rate"] == 1.0
    assert summary["avg_total_latency_sec"] == 2.1
