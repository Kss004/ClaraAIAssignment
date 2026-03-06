#!/usr/bin/env python3
"""Transcribe audio recordings using faster-whisper.

Usage:
    python transcribe.py <recording_folder_path> [--force] [--model base]

Outputs:
    - transcript.txt in the recording folder
    - JSON to stdout with transcript_path and chat_data
"""

import argparse
import json
import sys
from pathlib import Path

from utils import parse_chat_txt, logger


def find_audio_file(recording_dir: Path) -> Path | None:
    """Find the audio file in a Zoom recording directory."""
    # Try audio*.m4a first (Zoom convention)
    for pattern in ["audio*.m4a", "*.m4a", "*.mp3", "*.wav", "*.mp4"]:
        files = list(recording_dir.glob(pattern))
        if files:
            return files[0]
    return None


def transcribe_audio(audio_path: Path, model_size: str = "base") -> str:
    """Transcribe audio file using faster-whisper."""
    from faster_whisper import WhisperModel

    logger.info(f"Loading Whisper model ({model_size})...")
    model = WhisperModel(model_size, device="cpu", compute_type="int8")

    logger.info(f"Transcribing {audio_path.name}...")
    segments, info = model.transcribe(str(audio_path), beam_size=5)

    logger.info(f"Detected language: {info.language} (probability: {info.language_probability:.2f})")

    transcript_parts = []
    for segment in segments:
        transcript_parts.append(segment.text.strip())

    transcript = " ".join(transcript_parts)
    logger.info(f"Transcription complete: {len(transcript)} characters")
    return transcript


def transcribe_recording(recording_dir: Path, force: bool = False,
                         model_size: str = "base") -> dict:
    """Transcribe a single recording directory.

    Returns dict with transcript_path, chat_data, and status.
    """
    transcript_path = recording_dir / "transcript.txt"

    # Idempotency: skip if already transcribed
    if transcript_path.exists() and not force:
        logger.info(f"Transcript already exists: {transcript_path} (use --force to re-transcribe)")
        transcript = transcript_path.read_text(encoding="utf-8")
    else:
        audio_file = find_audio_file(recording_dir)
        if not audio_file:
            logger.error(f"No audio file found in {recording_dir}")
            return {"status": "error", "error": "No audio file found"}

        transcript = transcribe_audio(audio_file, model_size)

        # Append chat.txt data as supplementary section
        chat_path = recording_dir / "chat.txt"
        chat_data = parse_chat_txt(chat_path)
        if chat_data["raw_lines"]:
            transcript += "\n\n--- CHAT DATA (from Zoom chat) ---\n"
            for line in chat_data["raw_lines"]:
                transcript += f"{line}\n"

        transcript_path.write_text(transcript, encoding="utf-8")
        logger.info(f"Saved transcript to {transcript_path}")

    # Parse chat data separately for structured output
    chat_path = recording_dir / "chat.txt"
    chat_data = parse_chat_txt(chat_path)

    return {
        "status": "success",
        "transcript_path": str(transcript_path),
        "chat_data": chat_data,
        "folder": recording_dir.name
    }


def main():
    parser = argparse.ArgumentParser(description="Transcribe call recordings with Whisper")
    parser.add_argument("recording_dir", help="Path to recording folder")
    parser.add_argument("--force", action="store_true", help="Re-transcribe even if transcript exists")
    parser.add_argument("--model", default="base", help="Whisper model size (tiny/base/small/medium)")
    args = parser.parse_args()

    recording_dir = Path(args.recording_dir)
    if not recording_dir.is_dir():
        logger.error(f"Not a directory: {recording_dir}")
        sys.exit(1)

    result = transcribe_recording(recording_dir, force=args.force, model_size=args.model)

    # Output JSON to stdout for n8n to capture
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
