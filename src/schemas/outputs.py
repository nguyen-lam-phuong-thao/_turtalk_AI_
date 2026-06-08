from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, ValidationError


class LLMStructuredOutput(BaseModel):
    ai_reply: str = Field(min_length=1)
    detected_entities: list[str] = Field(default_factory=list)
    should_continue: bool
    feedback: str = Field(min_length=1)
    next_step: str = Field(min_length=1)


class ASRResult(BaseModel):
    audio_input: str
    partial_transcripts: list[str] = Field(default_factory=list)
    final_transcript: str
    latency_sec: float = Field(ge=0)
    sample_rate: int = Field(gt=0)
    chunk_count: int = Field(ge=0)
    reference_transcript: Optional[str] = None
    wer: Optional[float] = Field(default=None, ge=0)


class LLMResult(BaseModel):
    provider: str
    model: str
    transcript_input: str
    raw_output: str
    structured_output: LLMStructuredOutput
    first_token_sec: float = Field(ge=0)
    full_response_sec: float = Field(ge=0)
    json_valid: bool


class TTSChunkResult(BaseModel):
    text: str
    file_path: str
    duration_sec: float = Field(ge=0)
    latency_sec: float = Field(ge=0)


class TTSResult(BaseModel):
    model: str
    chunk_count: int = Field(ge=0)
    audio_files: list[str] = Field(default_factory=list)
    latency_sec: float = Field(ge=0)
    combined_audio_file: str


class PipelineResult(BaseModel):
    run_id: str
    mode: str
    scenario_id: str
    asr: ASRResult
    llm: LLMResult
    tts: TTSResult
    total_latency_sec: float = Field(ge=0)
    status: str
    error: Optional[str] = None


class ASREvalSummary(BaseModel):
    final_transcript: str
    partial_transcripts: list[str] = Field(default_factory=list)
    wer: Optional[float] = Field(default=None, ge=0)
    latency_sec: float = Field(ge=0)


class LLMEvalSummary(BaseModel):
    provider: str
    model: str
    first_token_sec: float = Field(ge=0)
    full_response_sec: float = Field(ge=0)
    json_valid: bool
    ai_reply: str
    detected_entities: list[str] = Field(default_factory=list)
    feedback: str


class TTSEvalSummary(BaseModel):
    model: str
    chunk_count: int = Field(ge=0)
    audio_files: list[str] = Field(default_factory=list)
    latency_sec: float = Field(ge=0)


class EvalRunRecord(BaseModel):
    run_id: str
    timestamp: datetime
    mode: str
    scenario_id: str
    audio_input: str
    reference_transcript: Optional[str] = None
    asr: ASREvalSummary
    llm: LLMEvalSummary
    tts: TTSEvalSummary
    total_latency_sec: float = Field(ge=0)
    status: str
    error: Optional[str] = None


def validate_structured_output_json(payload: str) -> LLMStructuredOutput:
    return LLMStructuredOutput.model_validate_json(payload)


def is_valid_structured_output_json(payload: str) -> bool:
    try:
        validate_structured_output_json(payload)
    except ValidationError:
        return False
    return True
