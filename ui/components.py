from __future__ import annotations

import base64
import hashlib
from datetime import datetime, timezone
from pathlib import Path

from src.schemas.outputs import PipelineResult


APP_DIR = Path(__file__).resolve().parents[1]
UPLOADS_DIR = APP_DIR / "outputs" / "uploads"
ASSETS_DIR = APP_DIR / "assets"
MASCOT_PATH = ASSETS_DIR / "turtalk-turtle.png"


def persist_uploaded_audio(uploaded_audio) -> Path:  # type: ignore[no-untyped-def]
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    suffix = Path(uploaded_audio.name).suffix or ".wav"
    safe_name = sanitize_name(Path(uploaded_audio.name).stem)
    digest = hashlib.sha1(uploaded_audio.getvalue()).hexdigest()[:8]
    output_path = UPLOADS_DIR / f"{safe_name}_{digest}{suffix}"
    output_path.write_bytes(uploaded_audio.getvalue())
    return output_path


def persist_live_raw_debug_audio(uploaded_audio, debug_audio_dir: Path) -> tuple[Path, str]:  # type: ignore[no-untyped-def]
    debug_audio_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%f")
    suffix = Path(uploaded_audio.name).suffix or ".wav"
    output_path = debug_audio_dir / f"live_raw_{timestamp}{suffix}"
    output_path.write_bytes(uploaded_audio.getvalue())
    return output_path, timestamp


def artifact_paths(result: PipelineResult, settings) -> tuple[Path, Path]:  # type: ignore[no-untyped-def]
    audio_input_path = Path(result.asr.audio_input)
    stem = audio_input_path.stem
    transcript_json_path = settings.paths.transcript_dir / f"{stem}.json"
    llm_json_path = settings.paths.llm_dir / f"{stem}.json"
    return transcript_json_path, llm_json_path


def sanitize_name(name: str) -> str:
    cleaned = "".join(char if char.isalnum() or char in {"_", "-"} else "_" for char in name)
    collapsed = "_".join(part for part in cleaned.split("_") if part)
    return collapsed or "student_audio"


def entity_chips(entities: list[str]) -> str:
    return "".join(f'<span class="chip">{entity}</span>' for entity in entities)


def content_card(title: str, body: str, tone: str = "sky", body_is_html: bool = False) -> str:
    body_markup = body if body_is_html else body.replace("\n", "<br>")
    return f"""
    <div class="content-card tone-{tone}">
      <div class="content-title">{title}</div>
      <div class="content-body">{body_markup}</div>
    </div>
    """


def status_card(title: str, items: list[str]) -> str:
    list_items = "".join(f"<li>{item}</li>" for item in items)
    return f"""
    <div class="status-card">
      <div class="content-title">{title}</div>
      <ul>{list_items}</ul>
    </div>
    """


def timeline_html(items: list[str]) -> str:
    timeline_items = "".join(
        f"""
        <div class="timeline-item">
          <div class="timeline-dot"></div>
          <div class="timeline-copy">{item}</div>
        </div>
        """
        for item in items
    )
    return f'<div class="timeline-card">{timeline_items}</div>'


def mascot_data_uri() -> str:
    mascot_path = MASCOT_PATH if MASCOT_PATH.exists() else APP_DIR / "image.png"
    encoded = base64.b64encode(mascot_path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"
