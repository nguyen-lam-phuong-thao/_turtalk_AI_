from src.utils.chunking import TextChunker, chunk_text


def test_chunk_text_flushes_on_punctuation() -> None:
    chunker = TextChunker(max_tokens=10)
    chunks = chunker.push("I would like a cold milk tea.")
    assert chunks == ["I would like a cold milk tea."]


def test_chunk_text_flushes_on_token_limit() -> None:
    chunks = chunk_text(
        "one two three four five six seven eight nine ten eleven",
        max_tokens=10,
    )
    assert chunks[0] == "one two three four five six seven eight nine ten"
    assert chunks[1] == "eleven"


def test_chunker_keeps_remainder_until_flush() -> None:
    chunker = TextChunker(max_tokens=10)
    assert chunker.push("hello there") == []
    assert chunker.flush() == "hello there"
