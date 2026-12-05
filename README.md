# pdf-to-video

[![test](https://github.com/mahditaati/pdf-to-video/actions/workflows/test.yml/badge.svg)](https://github.com/mahditaati/pdf-to-video/actions/workflows/test.yml)

A command-line tool that turns PDF files (slides, reports, documents) into
small MP4 videos. Each page is shown for a fixed time, and a music file can
be added in the background.

![Three frames from a converted PDF](docs/screenshot.png)

The frames above come from a 3-page PDF with landscape and portrait pages.
All pages are put on one canvas without stretching; here the padding colour
is dark (`--bg-color "#222222"`), the default is white.

## Features

- Renders every page with PyMuPDF and encodes the video with FFmpeg, as H.264
  (plays everywhere) or AV1 (about half the size, sharper text).
- Pages of different sizes are centred on one canvas with a padding colour.
- Background music is looped or cut to the video length and faded out at the end.
- Converts a single file or a whole folder (optionally with subfolders) in
  parallel; a broken, empty or password-protected PDF is reported and the
  rest of the batch continues.
- Existing videos are skipped unless `--overwrite` is given.
- Output is written to a temporary file first, so a failed run never leaves
  a half-written video.
- All settings can be set in `config.yaml` or on the command line.

## Requirements

- Python 3.10 or newer
- FFmpeg (`brew install ffmpeg` or `sudo apt install ffmpeg`)

## How to run

```bash
git clone https://github.com/mahditaati/pdf-to-video.git
cd pdf-to-video
make install          # creates .venv and installs the dependencies
```

Put your PDFs in `input/` and (optionally) one music file in `music/`, then:

```bash
./run.sh              # or: make run
```

Videos are written to `output/` with the same names (`slides.pdf` -> `slides.mp4`).

Other examples:

```bash
./run.sh document.pdf              # convert one file
./run.sh -s 2.5                    # 2.5 seconds per page
./run.sh -r                        # include subfolders, keep the folder structure
./run.sh --volume 0.1 --fade-out 3 # quieter music, longer fade
./run.sh --crf 20 --width 1920     # sharper, larger files
./run.sh --codec av1               # smaller files, needs a newer player
./run.sh dry                       # list what would be converted
./run.sh overwrite                 # convert again and replace old videos
make test                          # run the tests
```

`./run.sh` uses `.venv` if it exists. Without the script:
`PYTHONPATH=src python -m pdf2video.cli --help`, or `pip install .` and then `pdf2video --help`.

## Options

| `config.yaml` | Command line | Default | Meaning |
|---|---|---|---|
| `input_folder` | `-i`, `--input` | `input` | PDF file or folder |
| `output_folder` | `-o`, `--output` | `output` | Output folder (or an `.mp4` name for one file) |
| `seconds_per_page` | `-s` | `1.0` | Seconds each page is shown |
| `music_file` | `-m`, `--music` | first audio file in `music/` | Background music |
| `music_volume` | `--volume` | `0.15` | Music volume (`config.yaml` sets 0.40) |
| `music_fade_out_seconds` | `--fade-out` | `2.0` | Fade-out at the end |
| `render_width` | `-w`, `--width` | `960` | Video width in pixels |
| `background_color` | `--bg-color` | `#FFFFFF` | Padding colour |
| `fps` | `--fps` | `2` | Frame rate (raised automatically for very short pages) |
| `codec` | `--codec` | `h264` | `h264` or `av1` |
| `crf` | `--crf` | `28` for h264, `34` for av1 | Quality, lower is sharper and larger (h264 0-51, av1 0-63) |
| `preset` | `--preset` | `veryslow` | Encoder speed preset, slower gives smaller files |
| `audio_bitrate` | `--bitrate` | `32k` | AAC bitrate |
| `audio_channels` | `--channels` | `mono` | `mono` or `stereo` |
| `workers` | `--workers` | half of the CPU cores | Parallel conversions |
| `recursive` | `-r` | `false` | Scan subfolders |
| `overwrite` | `--overwrite` | `false` | Replace existing videos |
| `log_file` | `--log-file` | none | Also write the log to a file |
| `ffmpeg_path` | `--ffmpeg-path` | found automatically | Path to `ffmpeg` |

Also: `--dry-run`, `--verbose`, `-c/--config` for another config file.

The defaults aim for small files: a 3-page document with music is about 20 KB.
For text-heavy pages with small fonts use `--crf 20 --width 1920`.

## Choosing a codec

Measured on a 10-page PDF of slides with small text, 960 px wide, video only.
Quality is SSIM against the rendered pages, in dB (higher is closer to the original).

| Codec | CRF | Size | Quality |
|---|---|---|---|
| H.264 (default) | 28 | 216 KB | 29.4 dB |
| H.264 | 23 | 277 KB | 33.6 dB |
| AV1 | 40 | 84 KB | 33.9 dB |
| AV1 (default for av1) | 34 | 98 KB | 36.7 dB |

- `h264` plays on every phone, computer and browser. Use it when you share
  the file and don't know where it will be opened.
- `av1` gives less than half the size with sharper text. It plays in current
  Chrome, Firefox, Edge, Android, on YouTube and on newer Apple devices
  (iPhone 15 Pro and later, Macs with M3 and later), but not on older iPhones
  and Macs. Encoding is a few times slower.
- AV1 needs an FFmpeg build with `libsvtav1` (the Homebrew and Ubuntu 24.04
  packages have it). Without it the tool stops with a clear message.
- Background music is AAC with both codecs, about 4 KB per second at 32k.

## Choosing a preset

CRF sets the quality target; the preset sets how hard the encoder works to
reach it. A slower preset tries more options for every block of the frame
(motion search range and method, block partitions, rate-distortion
decisions, trellis quantization), so it finds a cheaper way to store the same
picture. The result is a smaller file, often at slightly higher quality, at
the cost of encoding time. Decoding speed does not change.

For h264 the preset is passed to x264 as is. A few x264 settings are fixed by
the tool for slides (`keyint`, `scenecut=0`, `bframes=8`, `ref=4`,
`aq-mode=2`), so they stay the same on every preset. For av1 the name is
mapped to an SVT-AV1 preset number (lower is slower):

| `--preset` | ultrafast | superfast | veryfast | faster | fast | medium | slow | slower | veryslow |
|---|---|---|---|---|---|---|---|---|---|
| SVT-AV1 | 12 | 11 | 10 | 9 | 8 | 6 | 4 | 3 | 2 |

Measured on the same 10-page PDF as above (960 px, video only, default CRF,
encode time on a laptop):

| Preset | h264 size | h264 quality | h264 time | av1 size | av1 quality | av1 time |
|---|---|---|---|---|---|---|
| ultrafast | 415 KB | 26.4 dB | 0.1 s | 425 KB | 17.6 dB | 0.4 s |
| fast | 293 KB | 28.6 dB | 0.1 s | 212 KB | 32.1 dB | 0.5 s |
| medium | 293 KB | 28.4 dB | 0.1 s | 181 KB | 32.7 dB | 0.9 s |
| slow | 295 KB | 29.3 dB | 0.2 s | 159 KB | 33.8 dB | 1.8 s |
| veryslow (default) | 216 KB | 29.4 dB | 0.2 s | 98 KB | 36.7 dB | 3.9 s |

How to choose:

- Keep `veryslow`. The video has only 2 frames per second and the pages do
  not move, so even the slowest preset takes a few seconds per document.
  This is very different from normal video, where `veryslow` can take hours.
- Use `fast` or `medium` only for large batches when encoding time matters
  more than size, mostly with `av1`, where the time difference is bigger.
- Avoid `ultrafast` with `av1`: SVT-AV1 preset 12 drops a lot of quality on
  small text.
- To change quality, change `--crf`, not the preset.

## How it works

1. `config.py` reads `config.yaml`, applies the command-line flags and checks every value.
2. `batch.py` finds the PDFs, decides the output paths and runs one job per file
   in a process pool.
3. `renderer.py` renders each page to a PNG in a temporary folder and pads it
   to the canvas size (the widest page width, the tallest scaled height).
4. `audio.py` finds the music file and builds the volume and fade filter.
5. `encoder.py` runs FFmpeg (libx264 or libsvtav1) on the PNG sequence and the
   looped music, then moves the finished video into place.

## Files

```text
src/pdf2video/   cli, config, batch, renderer, audio, encoder, ffmpeg_check
tests/           unit tests and an end-to-end test (needs FFmpeg)
config.yaml      settings with comments
run.sh           shortcut script used by the Makefile
input/ music/ output/   default folders (contents are not tracked)
```

## License

AGPL-3.0, because it uses [PyMuPDF](https://pymupdf.readthedocs.io/), which is
licensed under AGPL-3.0. Only use music you are allowed to publish in your videos.
