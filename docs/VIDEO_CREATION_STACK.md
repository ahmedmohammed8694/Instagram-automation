# Video Creation Stack & Requirements

Audit of `D:\My Applications\Instagram Automation` for creating realistic, high-retention 9:16 Reels & YouTube Shorts.

## 1. Already Installed & Ready
- **Video / Audio Engine:** `ffmpeg` & `ffprobe` (`C:\ffmpeg\bin\`)
- **Speech Transcription:** `whisper-cli` + `ggml-large-v3.bin` (`~/.cache/hyperframes/whisper/models/`)
- **Smart Framing & Senses:** `opencv-python` (`cv2`), `mediapipe`, `numpy`, `Pillow` (`PIL`), `models/face_landmarker.task`, `models/yamnet.tflite`
- **AI Scripting / Briefs / Study:** `anthropic`, `google.genai` (configured via **Settings → AI**)
- **Runtime for Motion Templates:** `node` & `npm`

## 2. Optional Upgrades for Realistic AI Videos
| Need | Recommended Tool / Skill | Why |
|---|---|---|
| **Realistic AI voiceover (free)** | `edge-tts` (`pip install edge-tts`) | Natural neural voices for original narration without paid keys |
| **Studio voice / SFX / music** | **ElevenLabs** (API / MCP) | Ultra-realistic voiceovers, sound effects & background beds |
| **Animated captions & motion graphics** | **Remotion** (`remotion-best-practices`, `remotion-captions`) | Word-by-word kinetic captions, progress bars, hook cards |
| **AI-generated realistic B-roll / video** | **Fal.ai** (`fal-generate`, `fal-upscale`) / **RunAPI** | Generate original scenes from your brief's `script_outline` |

## 3. Best-Practice Specs for Reels & Shorts
- **Aspect ratio:** `9:16` (`1080×1920`), `yuv420p`, `+faststart`
- **Frame rate:** `30 fps` (avoids Instagram `ProcessingFailedError` seen on large 60 fps / 8 Mbps files)
- **Bitrate / Size:** `≤ 4 Mbps` H.264, AAC `44100 Hz` stereo `128k`, under `25–30 MB` for reliable Instagram API uploads
- **Length:** `15–55 s` (under `60 s` for YouTube Shorts)
- **Hook:** peak visual + on-screen text inside the first `2–3 s`
- **Audio:** normalized (`loudnorm`) with automatic fallback for silent clips
- **Rights:** publish only videos you own, created, or have written permission to use
