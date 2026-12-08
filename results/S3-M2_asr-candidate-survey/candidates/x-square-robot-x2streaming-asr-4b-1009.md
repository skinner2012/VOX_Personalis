# x-square-robot-x2streaming-asr-4b-1009

- Checkpoints: `x-square-robot/X2Streaming-ASR-4B-1009`
- Publisher: X-Square Robot
- Family: X-Square Robot X2Streaming-ASR (Voxtral Realtime with learned commit policy)
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value   | Note                              |
| -------------------------- | ------- | --------------------------------- |
| G1 publicly available      | yes     | not gated; weights in repo        |
| G2 license                 | yes     | Apache License 2.0                |
| G3 streaming               | yes     | LISTEN/DECODE every 80 ms         |
| G4 local streaming runtime | unclear | not verified: Linux and CUDA only |
| G5 fine-tuning path        | no      | no: owner repo is inference-only  |
| P1 native streaming        | yes     | incremental encoder and KV cache  |

Commercial and redistribution terms: Apache 2.0 permits commercial use and redistribution of the
weights, with a copy of the license, notices and a statement of significant changes
(MODEL_LICENSE.md).

## Notes

- G2: Apache License 2.0 for the weights (card and `MODEL_LICENSE.md`), derived from Voxtral Mini
  4B Realtime (also Apache 2.0). `MODEL_LICENSE.md` lists attribution duties and says the license
  grants no permission to infringe third-party rights.
- G5: the card says the weights were trained with the multi-stage recipe in the paper (arXiv
  2609.08672), but the owner states its repository is inference-only; `data_pipeline/join_emit.py`
  is data preparation, not a trainer.
- P1: the owner describes incremental encoding with a carried KV cache and no re-encoding. The
  demo also has a separate full-context offline mode (`demo/engine_adaptive.py`), which is not the
  streaming output.
- G4 not verified: a runtime for this checkpoint that runs on macOS or Apple Silicon (MPS or CPU):
  the owner README recommends Linux and a CUDA GPU and the loader defaults to cuda:0; no Apple
  Silicon run or statement was found.

## Evidence

### G1 — yes

- Source: model card metadata (publisher), HF API. Read: 2026-12-07. URL:
  `https://huggingface.co/api/models/x-square-robot/X2Streaming-ASR-4B-1009/revision/4c8df16b8d7f8b50c95590c4d7907436ebe4aa08`

  ```text
  "gated":false
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/x-square-robot/X2Streaming-ASR-4B-1009/blob/4c8df16b8d7f8b50c95590c4d7907436ebe4aa08/README.md`

  ```text
  huggingface-cli download x-square-robot/X2Streaming-ASR-4B-1009
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/x-square-robot/X2Streaming-ASR-4B-1009/blob/4c8df16b8d7f8b50c95590c4d7907436ebe4aa08/README.md`

  ```text
  license: apache-2.0
  ```

- Source: license text (publisher). Read: 2026-12-07. URL:
  `https://github.com/X-Square-Robot/X2Streaming-ASR/blob/79344066937583c2267b19440a037c65d23d1a1a/MODEL_LICENSE.md#L10-L11`

  ```text
  You may use, reproduce, modify, and redistribute the model weights, including
  for commercial purposes, subject to the terms of the Apache License 2.0.
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/x-square-robot/X2Streaming-ASR-4B-1009/blob/4c8df16b8d7f8b50c95590c4d7907436ebe4aa08/README.md`

  ```text
  learned commit policy (LISTEN / DECODE every 80 ms). Output is **append-only**
  ```

### G4 — unclear

- not verified: a runtime for this checkpoint that runs on macOS or Apple Silicon (MPS or CPU):
  the owner README recommends Linux and a CUDA GPU and the loader defaults to cuda:0; no Apple
  Silicon run or statement was found. Sources read:

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/X-Square-Robot/X2Streaming-ASR/blob/79344066937583c2267b19440a037c65d23d1a1a/README.md#L381-L381`

  ```text
  Linux, Python 3.11, and a CUDA-compatible NVIDIA GPU are recommended.
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/X-Square-Robot/X2Streaming-ASR/blob/79344066937583c2267b19440a037c65d23d1a1a/models/base.py#L20-L20`

  ```text
  def load_for_inference(self, model_path: str, device: str = "cuda:0", **kwargs):
  ```

### G5 — no

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/X-Square-Robot/X2Streaming-ASR/blob/79344066937583c2267b19440a037c65d23d1a1a/README.md#L67-L68`

  ```text
  This repository is **inference-only**: adaptive streaming and full-context offline
  inference, Transformers and vLLM backends, JSONL batch transcription, and a web
  ```

### P1 — yes

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/X-Square-Robot/X2Streaming-ASR/blob/79344066937583c2267b19440a037c65d23d1a1a/README.md#L63-L64`

  ```text
  - **Native causal streaming.** Only newly arrived audio is encoded, and history is
  reused through the KV cache instead of being recomputed or cut off by a sliding
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/x-square-robot/X2Streaming-ASR-4B-1009/blob/4c8df16b8d7f8b50c95590c4d7907436ebe4aa08/README.md`

  ```text
  Incremental encoding and LM KV-cache reuse; no full-audio re-encoding each step.
  ```
