from __future__ import annotations

import re
from dataclasses import dataclass, field


TOKEN_PATTERN = re.compile(r"\w+|[^\w\s]", re.UNICODE)
DEFAULT_PUNCTUATION = {".", "!", "?", ",", ";", ":"}


@dataclass
class TextChunker:
    max_tokens: int = 10
    punctuation: set[str] = field(default_factory=lambda: set(DEFAULT_PUNCTUATION))
    _buffer: str = ""

    def push(self, text: str) -> list[str]:
        self._buffer += text
        chunks: list[str] = []

        while True:
            split_index = self._find_split_index(self._buffer)
            if split_index is None:
                break
            chunk = self._buffer[:split_index].strip()
            self._buffer = self._buffer[split_index:].lstrip()
            if chunk:
                chunks.append(chunk)

        return chunks

    def flush(self) -> str:
        remainder = self._buffer.strip()
        self._buffer = ""
        return remainder

    def _find_split_index(self, text: str) -> int | None:
        token_count = 0
        for match in TOKEN_PATTERN.finditer(text):
            token = match.group(0)
            token_count += 1
            if token in self.punctuation:
                return match.end()
            if token_count >= self.max_tokens:
                return match.end()
        return None


def chunk_text(text: str, max_tokens: int = 10) -> list[str]:
    chunker = TextChunker(max_tokens=max_tokens)
    parts = chunker.push(text)
    remainder = chunker.flush()
    if remainder:
        parts.append(remainder)
    return parts
