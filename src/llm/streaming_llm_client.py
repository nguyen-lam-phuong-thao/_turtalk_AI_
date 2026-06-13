from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from openai import OpenAI
from pydantic import ValidationError

from config.scenarios import ScenarioDefinition
from config.settings import LLMSettings
from src.llm.base import LLMStreamChunk, StreamingLLM
from src.schemas.outputs import LLMResult, LLMStructuredOutput
from src.utils.latency import LatencyTracker


@dataclass
class _ReplyJsonStreamParser:
    json_delimiter: str
    reply_prefix: str = "REPLY:"
    _buffer: str = ""
    _reply_started: bool = False
    _json_started: bool = False

    def _delimiter_candidates(self) -> tuple[str, ...]:
        candidates = [self.json_delimiter]
        if "JSON:" not in candidates:
            candidates.append("JSON:")
        return tuple(candidate for candidate in candidates if candidate)

    def _find_delimiter(self, text: str) -> tuple[int, str] | None:
        matches: list[tuple[int, str]] = []
        for candidate in self._delimiter_candidates():
            index = text.find(candidate)
            if index != -1:
                matches.append((index, candidate))
        if not matches:
            return None
        return min(matches, key=lambda item: item[0])

    def consume(self, delta: str) -> list[str]:
        self._buffer += delta
        emitted: list[str] = []

        if not self._reply_started:
            prefix_index = self._buffer.find(self.reply_prefix)
            if prefix_index == -1:
                self._buffer = self._buffer[-len(self.reply_prefix) :]
                return emitted
            self._buffer = self._buffer[prefix_index + len(self.reply_prefix) :].lstrip()
            self._reply_started = True

        if self._json_started:
            return emitted

        delimiter_match = self._find_delimiter(self._buffer)
        if delimiter_match is not None:
            delimiter_index, delimiter = delimiter_match
            reply_text = self._buffer[:delimiter_index].rstrip()
            if reply_text:
                emitted.append(reply_text)
            self._buffer = self._buffer[delimiter_index + len(delimiter) :]
            self._json_started = True
            return emitted

        hold_back = max(max(len(item) for item in self._delimiter_candidates()) - 1, 0)
        if len(self._buffer) > hold_back:
            safe_text = self._buffer[:-hold_back] if hold_back else self._buffer
            if safe_text:
                emitted.append(safe_text)
            self._buffer = self._buffer[-hold_back:] if hold_back else ""
        return emitted

    def flush(self) -> str:
        if not self._reply_started or self._json_started:
            return ""
        text = self._buffer.strip()
        self._buffer = ""
        return text


class StreamingLLMClient(StreamingLLM):
    MAX_DEMO_TURNS = 2

    def __init__(self, settings: LLMSettings, prompt_path: Path) -> None:
        self.settings = settings
        self.prompt_path = prompt_path
        self.logger = logging.getLogger(self.__class__.__name__)

        if not self.settings.api_key:
            raise RuntimeError("LLM_API_KEY is missing")

        client_kwargs = {"api_key": self.settings.api_key}
        if self.settings.api_base:
            client_kwargs["base_url"] = self.settings.api_base
        self.client = OpenAI(**client_kwargs)

    def stream_coaching_reply(
        self,
        transcript: str,
        scenario: ScenarioDefinition,
        conversation_history: list[dict[str, str]] | None = None,
    ) -> Iterator[LLMStreamChunk]:
        tracker = LatencyTracker()
        raw_parts: list[str] = []
        parser = _ReplyJsonStreamParser(json_delimiter=self.settings.json_delimiter)
        current_turn_number = self._get_turn_number(conversation_history)

        stream = self.client.chat.completions.create(
            model=self.settings.model,
            messages=self._build_messages(
                transcript=transcript,
                scenario=scenario,
                conversation_history=conversation_history,
                current_turn_number=current_turn_number,
            ),
            temperature=self.settings.temperature,
            max_tokens=self.settings.max_tokens,
            stream=True,
        )

        for chunk in stream:
            delta = chunk.choices[0].delta.content or ""
            if not delta:
                continue
            tracker.mark_first_event()
            raw_parts.append(delta)
            for reply_part in parser.consume(delta):
                yield LLMStreamChunk(text=reply_part)

        flushed = parser.flush()
        if flushed:
            yield LLMStreamChunk(text=flushed)

        raw_output = "".join(raw_parts)
        result = self._build_result(
            transcript=transcript,
            raw_output=raw_output,
            first_token_sec=tracker.first_event_elapsed(),
            full_response_sec=tracker.elapsed(),
            current_turn_number=current_turn_number,
        )
        yield LLMStreamChunk(is_final=True, result=result)

    def _build_messages(
        self,
        transcript: str,
        scenario: ScenarioDefinition,
        conversation_history: list[dict[str, str]] | None = None,
        current_turn_number: int | None = None,
    ) -> list[dict[str, str]]:
        prompt_template = self.prompt_path.read_text(encoding="utf-8")
        system_prompt = (
            prompt_template.replace("{{target_level}}", scenario.target_level)
            .replace("{{scenario_title}}", scenario.title)
            .replace("{{scenario_description}}", scenario.description)
            .replace("{{entities_csv}}", ", ".join(scenario.entities))
            .replace("{{scenario_guidance}}", scenario.guidance)
        )

        messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
        history_messages = self._build_history_messages(conversation_history)
        messages.extend(history_messages)
        turn_number = current_turn_number or self._get_turn_number(conversation_history)
        is_final_turn = turn_number >= self.MAX_DEMO_TURNS
        turn_rule = (
            f"This is speaking turn {turn_number} of {self.MAX_DEMO_TURNS}. "
            "Reply briefly, end the demo politely, do not ask another question, "
            'set should_continue to false, and set next_step to "Practice complete. Reset the demo to start again."'
            if is_final_turn
            else f"This is speaking turn {turn_number} of {self.MAX_DEMO_TURNS}. "
            "Ask one short follow-up question, set should_continue to true, and use next_step for that follow-up."
        )
        messages.append(
            {
                "role": "user",
                "content": (
                    "Student transcript:\n"
                    f"{transcript.strip() or '[empty transcript]'}\n\n"
                    f"Turn rule: {turn_rule}\n\n"
                    "Return the required format now."
                ),
            }
        )
        return messages

    @staticmethod
    def _build_history_messages(
        conversation_history: list[dict[str, str]] | None,
        limit: int = 8,
    ) -> list[dict[str, str]]:
        if not conversation_history:
            return []

        normalized: list[dict[str, str]] = []
        for turn in conversation_history:
            role = str(turn.get("role", "")).strip().lower()
            if role not in {"user", "assistant"}:
                continue

            text = str(turn.get("text", "")).strip()
            if not text:
                continue

            normalized.append({"role": role, "content": text})

        return normalized[-limit:]

    def _build_result(
        self,
        transcript: str,
        raw_output: str,
        first_token_sec: float,
        full_response_sec: float,
        current_turn_number: int,
    ) -> LLMResult:
        structured_output, json_valid = self._parse_structured_output(
            raw_output,
            current_turn_number=current_turn_number,
        )
        return LLMResult(
            provider=self.settings.provider,
            model=self.settings.model,
            transcript_input=transcript,
            raw_output=raw_output,
            structured_output=structured_output,
            first_token_sec=first_token_sec,
            full_response_sec=full_response_sec,
            json_valid=json_valid,
        )

    def _parse_structured_output(
        self,
        raw_output: str,
        current_turn_number: int,
    ) -> tuple[LLMStructuredOutput, bool]:
        reply_match = re.search(r"REPLY:\s*(.*?)\s*JSON:", raw_output, re.DOTALL)
        json_match = re.search(r"JSON:\s*(\{.*\})\s*$", raw_output, re.DOTALL)

        fallback_reply = reply_match.group(1).strip() if reply_match else raw_output.strip()
        if not reply_match and fallback_reply.upper().startswith("REPLY:"):
            fallback_reply = fallback_reply.split(":", 1)[1].strip() or fallback_reply
        is_final_turn = current_turn_number >= self.MAX_DEMO_TURNS
        fallback = LLMStructuredOutput(
            ai_reply=fallback_reply or "Could you try ordering your drink again?",
            detected_entities=[],
            should_continue=not is_final_turn,
            feedback="Keep your answer short and related to the drink order.",
            next_step=(
                "Practice complete. Reset the demo to start again."
                if is_final_turn
                else "Say the drink you want, for example: I would like a cold milk tea."
            ),
        )

        if not json_match:
            return fallback, False

        json_payload = json_match.group(1).strip()
        try:
            payload = json.loads(json_payload)
            structured = LLMStructuredOutput.model_validate(payload)
            return structured, True
        except (json.JSONDecodeError, ValidationError):
            return fallback, False

    @classmethod
    def _get_turn_number(
        cls,
        conversation_history: list[dict[str, str]] | None,
    ) -> int:
        history_messages = cls._build_history_messages(conversation_history)
        completed_turns = len(history_messages) // 2
        return min(completed_turns + 1, cls.MAX_DEMO_TURNS)
