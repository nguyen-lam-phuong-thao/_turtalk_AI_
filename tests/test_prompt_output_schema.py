import pytest
from pydantic import ValidationError

from src.schemas.outputs import validate_structured_output_json


def test_structured_output_schema_valid() -> None:
    payload = """
    {
      "ai_reply": "What drink would you like?",
      "detected_entities": ["coffee"],
      "should_continue": true,
      "feedback": "Your answer is clear.",
      "next_step": "Say hot or cold."
    }
    """
    result = validate_structured_output_json(payload)
    assert result.ai_reply == "What drink would you like?"


def test_structured_output_schema_invalid() -> None:
    payload = """
    {
      "ai_reply": "",
      "detected_entities": ["coffee"],
      "feedback": "ok",
      "next_step": "Say hot or cold."
    }
    """
    with pytest.raises(ValidationError):
        validate_structured_output_json(payload)
