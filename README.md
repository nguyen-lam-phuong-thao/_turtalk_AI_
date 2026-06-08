# Turtalk AI Realtime Demo

Standalone mini demo for the `Turtalk AI Speaking Coach` flow:

`Student speech -> Streaming ASR -> Streaming LLM -> Chunked Piper TTS -> Save/play audio response`

This demo is intentionally isolated from the main repo. It prioritizes `file` mode first and keeps `realtime` mode as an optional microphone path.

## What it does

- Streams audio chunks into local `sherpa-onnx` Zipformer ASR.
- Sends the final transcript to a streaming LLM client.
- Buffers LLM deltas into short text chunks and synthesizes each chunk with Piper.
- Saves transcript JSON, LLM JSON, audio output, JSONL eval log, and a markdown benchmark report.

## Project Layout

```text
turtalk_ai_realtime_demo/
├── README.md
├── requirements.txt
├── .env.example
├── config/
├── prompts/
├── samples/
├── outputs/
├── src/
└── tests/
```

## Requirements

- Python 3.12+
- Local ASR model files for `sherpa-onnx` streaming Zipformer
- Local Piper voice installed
- An API key for an OpenAI-compatible streaming chat completion endpoint

## Install

```bash
cd turtalk_ai_realtime_demo
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Configure

Edit `.env` and set at minimum:

- `LLM_API_KEY`
- `LLM_MODEL`
- `ASR_TOKENS_PATH`
- `ASR_ENCODER_PATH`
- `ASR_DECODER_PATH`
- `ASR_JOINER_PATH`
- `PIPER_VOICE_MODEL`

Note: the demo does not auto-download ASR or Piper models. You need to download those model files yourself and point the env vars to their local paths.

Optional:

- `LLM_API_BASE` for OpenAI-compatible providers
- `PIPER_COMMAND` if you do not want the default `python3 -m piper`
- `PIPER_VOICE_CONFIG` if your Piper setup needs an explicit `.onnx.json` path
- `PIPER_TIMEOUT_SEC` to fail fast if Piper hangs waiting for input
- `OUTPUT_DIR` to change artifact location
- `PLAYBACK_ENABLED=true` to auto-play the final WAV

## Run

File mode:

```bash
python3 -m src.main --mode file --audio samples/student_01.wav
```

Non-WAV inputs such as `.m4a` are also accepted if `ffmpeg` is installed. The demo will convert them to a temporary WAV before running ASR.

Realtime mode:

```bash
python3 -m src.main --mode realtime
```

Streamlit demo:

```bash
streamlit run streamlit_app.py
```

The Streamlit app supports both microphone recording through `st.audio_input` and file upload through `st.file_uploader` [sources: https://docs.streamlit.io/develop/api-reference/widgets/st.audio_input, https://docs.streamlit.io/develop/api-reference/widgets/st.file_uploader].

With a reference transcript for WER:

```bash
python3 -m src.main --mode file --audio samples/student_01.wav --reference-transcript "i would like a cold milk tea"
```

## Outputs

Each run writes artifacts under `outputs/`:

- `outputs/transcripts/<audio_stem>.json`
- `outputs/llm/<audio_stem>.json`
- `outputs/audio/reply_001.wav`
- `outputs/logs/eval_runs.jsonl`
- `outputs/benchmark_report.md`

The logger appends one JSONL record per run and regenerates the markdown benchmark summary.

## Realtime Notes

`realtime` mode depends on `sounddevice` and a working microphone. It uses chunked audio capture and the same downstream LLM/TTS flow. If microphone capture is not ready in your environment, use `file` mode first.

## Design Notes

- `src/main.py` only parses CLI args and dispatches pipelines.
- `asr/`, `llm/`, and `tts/` are isolated adapters.
- Scenario logic lives in the prompt and scenario config, not inside ASR or TTS.
- Chunking logic is centralized in `src/utils/chunking.py`.
- Eval logging is isolated in `src/eval/`.

## Tests

```bash
python3 -m pytest tests
```

The included tests cover:

- text chunking behavior
- metric calculation
- schema validation for LLM structured output
