# Specifications

This directory contains **authoritative specifications** for each milestone
in Project VOX Personalis.

All code in this repository is expected to conform to the behavior, inputs,
outputs, and non-goals defined here.

Specs are written before implementation and may evolve over time, but changes
must be explicit and documented.

## Index

### Stage 1

- [S1-M0](S1-M0-data-inventory.md) — Data Inventory & Risk Scan
- [S1-M1](S1-M1-dataset-versioning.md) — Dataset Versioning (v1)
- [S1-M2](S1-M2-baseline-and-offline-evaluation.md) — Baseline Model & Offline Evaluation
- [S1-M3](S1-M3-personalization-fine-tuning.md) — Personalization & Fine-Tuning
- [S1-M4](S1-M4-targeted-improvements.md) — Targeted Improvements & Controlled Model Upgrades
- [S1-M4a](S1-M4a-error-analysis.md) — Error Analysis & Targeted Improvement Hypotheses
- [S1-M4b](S1-M4b-normalization-fix.md) — Normalization Fix
- [S1-M5](S1-M5-model-capacity-scaling.md) — Model Capacity Scaling (val WER 47.95%, deterministic)
- [S1-M6](S1-M6-minimal-viable-serving.md) — Minimal Viable Serving (MVS)
- [S1-M7](S1-M7-feedback-loop-correction-fine-tuning.md) — Feedback Loop & Correction Fine-Tuning
  (val WER 34.05%, −13.90 pts)

### Stage 2

- [S2](S2-moonshine-gemma-pipeline.md) — Moonshine v2 + Gemma 4 ASR Pipeline
  (replaces Whisper; Chrome demo; AX integration stub)
- [S2](S2-sherpa-zipformer-gemma-pipeline.md) — Sherpa-ONNX + Streaming Zipformer + Gemma 4 Pipeline
- [S2](S2-whisperlivekit-gemma-pipeline.md) — WhisperLiveKit + Whisper LoRA + Gemma 4 Pipeline

### Stage 3

- [S3](S3-personal-voice-dictation.md) — Personal Voice Dictation on macOS
