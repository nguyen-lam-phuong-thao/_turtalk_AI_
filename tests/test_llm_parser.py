from pathlib import Path

from config.settings import _decode_escaped_text
from src.llm.streaming_llm_client import _ReplyJsonStreamParser


def test_decode_escaped_json_delimiter() -> None:
    assert _decode_escaped_text(r"\nJSON:", "\nJSON:") == "\nJSON:"


def test_stream_parser_stops_before_json_with_escaped_newline_delimiter() -> None:
    parser = _ReplyJsonStreamParser(json_delimiter="\nJSON:")
    chunks = parser.consume(
        'REPLY: What size do you want? Small, medium, or large?\nJSON: {"ai_reply":"..."}'
    )
    assert chunks == ["What size do you want? Small, medium, or large?"]
    assert parser.flush() == ""


def test_stream_parser_falls_back_to_plain_json_delimiter() -> None:
    parser = _ReplyJsonStreamParser(json_delimiter="\nJSON:")
    chunks = parser.consume(
        'REPLY: What size do you want? JSON: {"ai_reply":"What size do you want?"}'
    )
    assert chunks == ["What size do you want?"]
