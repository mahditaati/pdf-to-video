"""Video encoding module executing FFmpeg via subprocess."""

from __future__ import annotations

import logging
import os
from pathlib import Path
import subprocess
from typing import Optional
import uuid

from .audio import build_audio_filter

logger = logging.getLogger(__name__)

SVT_PRESETS = {
    "ultrafast": 12,
    "superfast": 11,
    "veryfast": 10,
    "faster": 9,
    "fast": 8,
    "medium": 6,
    "slow": 4,
    "slower": 3,
    "veryslow": 2,
}


class EncodeError(Exception):
    """Raised when FFmpeg encoding process fails."""


def encode_video(
    ffmpeg_exe: Path,
    frames_dir: Path,
    num_pages: int,
    seconds_per_page: float,
    output_file: Path,
    fps: int = 2,
    codec: str = "h264",
    crf: int = 28,
    preset: str = "veryslow",
    audio_file: Optional[Path] = None,
    audio_volume: float = 0.15,
    audio_fade_out_seconds: float = 2.0,
    audio_bitrate: str = "32k",
    audio_channels: str = "mono",
) -> Path:
    """Encode rendered page frames and background audio into an MP4 video."""
    output_file = Path(output_file).resolve()
    output_file.parent.mkdir(parents=True, exist_ok=True)

    random_token = uuid.uuid4().hex[:8]
    temp_output = output_file.with_name(
        f".tmp.{os.getpid()}.{random_token}.{output_file.name}"
    )

    total_duration = float(num_pages) * float(seconds_per_page)
    channels_count = 1 if str(audio_channels).lower() in ("mono", "1") else 2

    min_required_fps = int(1.0 / float(seconds_per_page)) + (1 if (1.0 / float(seconds_per_page)) % 1 > 1e-6 else 0)
    effective_fps = max(fps, min_required_fps)
    if effective_fps != fps:
        logger.debug(
            "Increased output fps from %d to %d to preserve all pages with fast duration (%.2fs/page)",
            fps,
            effective_fps,
            seconds_per_page,
        )

    frame_pattern = str(frames_dir / "page_%05d.png")

    cmd: list[str] = [
        str(ffmpeg_exe),
        "-y",
        "-framerate",
        str(1.0 / float(seconds_per_page)),
        "-i",
        frame_pattern,
    ]

    has_audio = audio_file is not None and Path(audio_file).is_file()
    if has_audio:
        cmd.extend([
            "-stream_loop",
            "-1",
            "-i",
            str(Path(audio_file).resolve()),
        ])

        filter_str = build_audio_filter(
            volume=audio_volume,
            total_duration=total_duration,
            fade_out_seconds=audio_fade_out_seconds,
            input_label="1:a",
            output_label="a",
        )

        audio_args = [
            "-c:a",
            "aac",
            "-b:a",
            str(audio_bitrate),
            "-ac",
            str(channels_count),
        ]
        if channels_count == 1:
            audio_args.extend(["-ar", "32000"])

        cmd.extend([
            "-filter_complex",
            filter_str,
            "-map",
            "0:v",
            "-map",
            "[a]",
            *audio_args,
        ])
    else:
        cmd.extend([
            "-map",
            "0:v",
        ])

    keyint = max(50, effective_fps * 10)
    if codec == "av1":
        video_args = [
            "-c:v",
            "libsvtav1",
            "-crf",
            str(crf),
            "-preset",
            str(SVT_PRESETS.get(preset, 4)),
            "-g",
            str(keyint),
            "-svtav1-params",
            "tune=0",
        ]
    else:
        x264_opts = (
            f"keyint={keyint}:min-keyint={effective_fps}:scenecut=0:"
            "bframes=8:b-adapt=2:ref=4:aq-mode=2"
        )
        video_args = [
            "-c:v",
            "libx264",
            "-crf",
            str(crf),
            "-preset",
            str(preset),
            "-tune",
            "stillimage",
            "-x264-params",
            x264_opts,
        ]

    cmd.extend([
        *video_args,
        "-pix_fmt",
        "yuv420p",
        "-r",
        str(effective_fps),
        "-t",
        f"{total_duration:.4f}".rstrip("0").rstrip("."),
        "-movflags",
        "+faststart",
        str(temp_output),
    ])

    logger.debug("Executing FFmpeg command: %s", " ".join(cmd))

    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )

        if proc.returncode != 0:
            err_snippet = proc.stderr[-1000:] if proc.stderr else "Unknown error"
            raise EncodeError(
                f"FFmpeg failed with exit code {proc.returncode}:\n{err_snippet}"
            )

        if not temp_output.is_file() or temp_output.stat().st_size == 0:
            raise EncodeError("FFmpeg produced an empty or missing output file.")

        temp_output.replace(output_file)
        logger.info("Successfully encoded video: %s", output_file)
        return output_file

    except Exception:
        if temp_output.exists():
            try:
                temp_output.unlink()
            except OSError:
                pass
        raise
