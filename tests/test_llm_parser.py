from pathlib import Path

from config.settings import _decode_escaped_text
from src.llm.streaming_llm_client import StreamingLLMClient, _ReplyJsonStreamParser
from config.scenarios import SCENARIOS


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


def test_build_messages_includes_recent_conversation_history(tmp_path: Path) -> None:
    prompt_path = tmp_path / "prompt.md"
    prompt_path.write_text("Scenario: {{scenario_title}}", encoding="utf-8")

    client = object.__new__(StreamingLLMClient)
    client.prompt_path = prompt_path

    history = [
        {"role": "user", "text": "I want a coffee, please.", "timestamp": "10:00"},
        {"role": "assistant", "text": "Sure. Hot or cold?", "timestamp": "10:00"},
        {"role": "user", "text": "I want a hot coffee.", "timestamp": "10:01"},
        {"role": "assistant", "text": "What size would you like?", "timestamp": "10:01"},
    ]

    messages = client._build_messages(
        transcript="Medium, please.",
        scenario=SCENARIOS["coffee_shop_drink"],
        conversation_history=history,
    )

    assert messages[0] == {
        "role": "system",
        "content": "Scenario: Ordering a drink at a coffee shop",
    }
    assert messages[1:5] == [
        {"role": "user", "content": "I want a coffee, please."},
        {"role": "assistant", "content": "Sure. Hot or cold?"},
        {"role": "user", "content": "I want a hot coffee."},
        {"role": "assistant", "content": "What size would you like?"},
    ]
    assert messages[-1] == {
        "role": "user",
        "content": "Student transcript:\nMedium, please.\n\nReturn the required format now.",
    }


def test_build_messages_limits_history_to_recent_turns(tmp_path: Path) -> None:
    prompt_path = tmp_path / "prompt.md"
    prompt_path.write_text("Scenario: {{scenario_title}}", encoding="utf-8")

    client = object.__new__(StreamingLLMClient)
    client.prompt_path = prompt_path

    history = [
        {"role": "user", "text": f"user-{index}"}
        if index % 2 == 0
        else {"role": "assistant", "text": f"assistant-{index}"}
        for index in range(12)
    ]

    messages = client._build_messages(
        transcript="latest",
        scenario=SCENARIOS["coffee_shop_drink"],
        conversation_history=history,
    )

    history_messages = messages[1:-1]
    assert len(history_messages) == 8
    assert history_messages[0]["content"] == "user-4"
    assert history_messages[-1]["content"] == "assistant-11"
