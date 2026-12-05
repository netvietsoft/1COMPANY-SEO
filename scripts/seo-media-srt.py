"""Produce SRT from a local publisher recording, with bounded memory.

Requires ffmpeg, ffprobe, NumPy, faster-whisper and an existing local CT2
Whisper model. Times refer to the supplied recording, including any ads.
"""

import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np
from faster_whisper import WhisperModel


def timestamp(seconds):
    ms = round(seconds * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def transcribe(source, output, model, language):
    ffmpeg = shutil.which("ffmpeg")
    probe = shutil.which("ffprobe")
    duration = float(subprocess.check_output([
        probe, "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(source),
    ]))
    speech = WhisperModel(str(model), device="cpu", compute_type="int8", cpu_threads=3)
    # Overlap supplies context at the cut. A cue belongs to the window
    # containing its midpoint; timestamps below prevent duplicate boundaries.
    window, overlap, index, last = 90, 3, 0, 0.0
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf8", dir=output.parent,
                                     suffix=".srt.part", delete=False) as f:
        work = Path(f.name)
        try:
            for start in range(0, int(np.ceil(duration)), window):
                seek = max(0, start - overlap)
                end = min(start + window, duration)
                raw = subprocess.check_output([
                    ffmpeg, "-v", "error", "-ss", str(seek), "-i", str(source), "-t",
                    str(end + overlap - seek), "-ac", "1", "-ar", "16000",
                    "-f", "f32le", "pipe:1",
                ])
                waveform = np.frombuffer(raw, dtype="<f4")
                if not len(waveform):
                    continue
                cues, _ = speech.transcribe(waveform, language=language, beam_size=1, vad_filter=True)
                for cue in cues:
                    left, right = seek + cue.start, min(seek + cue.end, duration)
                    if not (start <= (left + right) / 2 < end):
                        continue
                    left = max(left, last)
                    if left >= right or not cue.text.strip():
                        continue
                    index += 1
                    f.write(f"{index}\n{timestamp(left)} --> {timestamp(right)}\n{cue.text.strip()}\n\n")
                    last = right
                f.flush()
            if index == 0:
                raise ValueError("Speech recognition produced no cues")
        except BaseException:
            f.close()
            work.unlink(missing_ok=True)
            raise
    work.replace(output)
    print(f"{index} cues, {duration:.2f} seconds, {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--language", required=True, help="ISO language, e.g. en or vi")
    args = parser.parse_args()
    if not args.model.is_dir() or not args.source.is_file():
        parser.error("Local audio and model directory are required")
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        parser.error("ffmpeg and ffprobe must be installed on PATH")
    if args.source.resolve() == args.output.resolve() or args.output.suffix.lower() != ".srt":
        parser.error("Choose a separate .srt output file")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    transcribe(args.source, args.output, args.model, args.language)
