# Local AI Video Pipeline

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![CI](https://github.com/weinx001/local-ai-video-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/weinx001/local-ai-video-pipeline/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](pyproject.toml)

A compact, reproducible subset of a local-first AI short-drama pipeline built around ComfyUI, Wan2.2, OpenCV, and FFmpeg.

The repository focuses on the engineering around generative video rather than model weights: serial ComfyUI submission, strict shot validation, resumable manifests, bounded long-running jobs, automatic motion checks, and human review gates.

> **Status: experimental record, actively being polished.** This repository
> documents the Wan2.2 image-to-video route as it is being refined and
> improved — the engineering record and reproducible workflow for that
> route, including what was measured and what still needs work. It is not
> a finished product. Current Qwen-Image-2.1 work lives elsewhere and is
> **not** part of this repository; this repo focuses on the Wan2.2
> experiment.

![Generated short-drama contact sheet](docs/preview.jpg)

## Why this repository exists

Generating a video successfully is not the same as producing a usable shot. This pipeline treats them as separate problems:

1. Validate the requested Wan2.2 profile before submission.
2. Submit one ComfyUI job at a time and record a resumable manifest.
3. Run long jobs in the background with a lock and bounded status checks.
4. Measure motion, frozen frames, black frames, and decode integrity.
5. Require a separate visual review for faces, anatomy, props, and continuity.

## Measured results

The source workflow was exercised on an Apple M4 with 16 GB unified memory. These are local measurements, not universal performance claims.

| Wan2.2 profile | Output length | Steps | Measured time | Outcome |
|---|---:|---:|---:|---|
| 512x768 / 81 frames | 3.375 s | 20 | 2041.3 s | Quality baseline; human review WARN |
| 512x768 / 81 frames | 3.375 s | 4 | 420.4 s | 4.86x faster; preview quality |
| 384x576 / 61 frames | 2.542 s | 4 | 165.2 s | Fastest tested preview profile |
| 416x608 / 73 frames | 3.042 s | 4 | 240.3 s | Speed/composition compromise; preview only |

An end-to-end validation short was also assembled at 1080x1920, 30 fps, 31 seconds, with AAC audio, -14 LUFS normalization, and subtitle-safe placement. The source project reported zero TikTok format-check failures and zero warnings for that delivery profile.

See [docs/benchmarks.md](docs/benchmarks.md) for the measurement details and caveats.

The ROCm / MI300X validation plan in [docs/rocm-validation-plan.md](docs/rocm-validation-plan.md) has **not run yet** — the instance was destroyed on 2026-12-01 — and is deferred until new GPU budget is available.

## What is included

- `scripts/wan22_shots.py` - validates shot profiles, builds a ComfyUI API graph, submits jobs serially, waits with deadlines, and supports resume.
- `scripts/evaluate_wan22_action.py` - checks motion, freeze ratio, black ratio, first/last-frame difference, and decode integrity with OpenCV and ffprobe.
- `scripts/run_job_background.sh` - starts one exclusive long-running job and records PID, exit code, and logs.
- `scripts/check_job.sh` - returns a bounded status snapshot without tailing indefinitely.
- `scripts/session_budget.py` - reports multimodal agent-session payload growth before it reaches upstream limits.
- `scripts/make_contact_sheet.sh` - creates one compact review sheet after applying the session-budget gate.
- `scripts/make_example_start.py` - regenerates the synthetic placeholder start frame in `examples/` (standard library only).
- `tests/` - focused tests for graph construction, profile validation, job resumption inputs, and video metrics.
- `examples/shots.example.json` - a minimal preview request that can be inspected with `--dry-run`.
- `examples/example_start.png` - a generated placeholder start frame (not a real video frame); regenerate it any time with `python3 scripts/make_example_start.py`.

## Requirements

- Python 3.10+ (see `requires-python` in `pyproject.toml`)
- NumPy `1.26.4`, OpenCV Python (headless) `4.10.0` — pinned in `requirements.txt`; verified versions, see below
- FFmpeg and ffprobe on `PATH`, or explicit `FFMPEG_BIN` / `FFPROBE_BIN` environment variables
- A reachable ComfyUI instance (only for real jobs; `--dry-run` needs none of this)
- The model files and custom nodes listed in [Setup](#setup-comfyui-custom-nodes-and-models)

Model weights and generated media are intentionally not included. A full model set is roughly 13–14 GB — check disk space before downloading.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

## Setup: ComfyUI, custom nodes, and models

### 1. ComfyUI

Install ComfyUI from <https://github.com/comfyanonymous/ComfyUI> and start it (default `http://127.0.0.1:8188`).

### 2. Custom nodes

The default example shot uses only stock ComfyUI nodes plus one extension:

| Node | Source | Needed when |
|---|---|---|
| `UnetLoaderGGUF` | [ComfyUI-GGUF by city96](https://github.com/city96/ComfyUI-GGUF) — clone into `ComfyUI/custom_nodes/` | Always (loads the GGUF model) |
| `WanCameraEmbedding` | **Built into ComfyUI** (Wan2.2 Fun Camera Control, VideoX-Fun) — no install needed | Only when a shot sets `camera_pose` |
| `XiyouWan22FirstLastFrameToVideoLatent` | Project-specific node with an unverified public install link (checked 2026-12-05) | Only when a shot sets `end_image` / `middle_image` |
| `XiyouWan22CameraConditioning` | Project-specific node with an unverified public install link (checked 2026-12-05) | Only when a shot sets `camera_pose` |

Notes on the two `Xiyou…` nodes: they are project-specific variants, not the
public nodes of similar names. The closest public first/last-frame node is
[`Wan22FirstLastFrameToVideoLatent`](https://github.com/stduhpf/ComfyUI--Wan22FirstLastFrameToVideoLatent)
(GPL-3.0, installable via ComfyUI Manager) — its class name differs, so it
is **not** a drop-in replacement; using it requires changing the
`class_type` in `scripts/wan22_shots.py`. Shots without `end_image` /
`camera_pose` — including the bundled example — never touch these nodes.

### 3. Model files

| File | Source | Put it in |
|---|---|---|
| `Wan2.2-TI2V-5B-Q8_0.gguf` (~5.4 GB) | [QuantStack/Wan2.2-TI2V-5B-GGUF](https://huggingface.co/QuantStack/Wan2.2-TI2V-5B-GGUF) on Hugging Face (Apache-2.0) | `ComfyUI/models/unet/` |
| `umt5_xxl_fp8_e4m3fn_scaled.safetensors` | Official Wan2.2 release / Comfy-Org repackaged set | `ComfyUI/models/text_encoders/` |
| `wan2.2_vae.safetensors` | Official Wan2.2 release / Comfy-Org repackaged set | `ComfyUI/models/vae/` |

Verify the files are in place before submitting a real job; `--dry-run` does not check them.

## Quick start

Generate the placeholder start frame (standard library only, no ComfyUI
or models needed), then validate the example with `--dry-run`:

```bash
python3 scripts/make_example_start.py

python3 scripts/wan22_shots.py \
  --shots examples/shots.example.json \
  --input-dir examples \
  --output-dir /tmp/out \
  --runs-dir /tmp/runs \
  --dry-run
```

`--dry-run` validates the shot profile and prints the ComfyUI API graph it
would submit. It skips the start-frame file check, so it also runs on a
fresh clone before the placeholder is generated.

Run a real job in the background (needs ComfyUI running and the models above installed):

```bash
bash scripts/run_job_background.sh wan22-preview -- \
  python3 scripts/wan22_shots.py \
  --shots examples/shots.example.json \
  --input-dir examples \
  --output-dir /path/to/output \
  --runs-dir /path/to/runs
```

Check it once rather than tailing logs:

```bash
bash scripts/check_job.sh wan22-preview
```

Evaluate the output:

```bash
python3 scripts/evaluate_wan22_action.py /path/to/output/example_preview.mp4 \
  --json-out /path/to/runs/example_preview.eval.json
```

## Important limitations

- This is an experimental engineering showcase, not a one-click installer.
- The ComfyUI graph includes project-specific custom node names for optional first/last-frame and camera conditioning paths (see [Setup](#setup-comfyui-custom-nodes-and-models)).
- Automatic PASS means the file decodes and contains measurable motion. It does not prove that the face, hands, props, or story are usable.
- Preview resolutions are not a substitute for a production master.
- Third-party model and LoRA licenses remain the user's responsibility.

## Roadmap

- Separate pure Wan2.2 graph construction from optional project-specific custom nodes.
- Add checkpointable benchmark manifests and machine-readable environment capture.
- Expand evaluators for identity drift, prop continuity, and subtitle safe areas.

### Deferred for later

- Validate the same ComfyUI API workload on ROCm with AMD Instinct GPUs — plan not yet executed, MI300X instance destroyed 2026-12-01, see [docs/rocm-validation-plan.md](docs/rocm-validation-plan.md).
