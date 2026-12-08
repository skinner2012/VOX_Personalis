# qfuxa-qwen3-asr-0-6b-streaming

- Checkpoints: `qfuxa/qwen3-asr-0.6b-streaming`
- Publisher: qfuxa (runtime and training code in GitHub repo QuentinFuxa/Qwen3-ASR-causal, linked
  from the card)
- Family: qfuxa Qwen3-ASR causal streaming audio tower (fine-tune of Qwen/Qwen3-ASR-0.6B)
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value | Note                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| -------------------------- | ----- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G1 publicly available      | yes   | safetensors tower (746 MB) in the repo, not gated; the decoder and adapter come from the public base model Qwen/Qwen3-ASR-0.6B                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| G2 license                 | yes   | Apache-2.0 (card front matter and card text); base model Qwen/Qwen3-ASR-0.6B is Apache 2.0 per the card                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| G3 streaming               | yes   | causal tower encodes each 1.92 s block once with a KV cache; the stack emits live text                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| G4 local streaming runtime | yes   | owner's runtime qwen3-asr-causal: README table lists Apple Silicon, backend hf (pure torch/MPS), fp16, measured RTF 0.116; the code selects mps and the streamer appends mel chunks one by one                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| G5 fine-tuning path        | yes   | owner's experiments/qwen3-causal/scripts/train_tower_distill.py trains the block-causal tower by label-free self-distillation from the offline tower, resumable from a tower checkpoint; no transcript-supervised fine-tune of the causal tower is published (the README states the LoRA and 4k-line training scripts were removed; train_decoder_lora_ce.py is listed in the scripts directory but was not read); same owner: the HF card links QuentinFuxa/Qwen3-ASR-causal (L161) and that repo's README names this checkpoint as its tower (L3-L4); a label-free distillation recipe only, which is literally a G5 yes (note for T5) |
| P1 native streaming        | no    | the audio tower is append-only and never re-encodes, but the streamer regenerates a full text hypothesis from all cached audio embeddings at every chunk (speculative draft only verifies it), so the same audio is decoded again by the text decoder                                                                                                                                                                                                                                                                                                                                                                                    |

Commercial and redistribution terms: Apache 2.0: commercial use, modification and redistribution
allowed with the license text and notices kept.

## Evidence

### G1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/qfuxa/qwen3-asr-0.6b-streaming/blob/827e7ae1d4212cf3080440da728b4d063fd2eef1/README.md`

  ```text
  This repository contains **only the fine-tuned audio tower** (746 MB fp32
  safetensors). The decoder, adapter and feature extractor are loaded unchanged
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/qfuxa/qwen3-asr-0.6b-streaming/blob/827e7ae1d4212cf3080440da728b4d063fd2eef1/README.md`

  ```text
  license: apache-2.0
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/qfuxa/qwen3-asr-0.6b-streaming/blob/827e7ae1d4212cf3080440da728b4d063fd2eef1/README.md`

  ```text
  fine-tuned (embedding self-distillation, 143k steps total) to support
  block-causal streaming execution; everything else is unchanged. Released under
  Apache 2.0. The streaming runtime, benchmark suite and measured results live
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/qfuxa/qwen3-asr-0.6b-streaming/blob/827e7ae1d4212cf3080440da728b4d063fd2eef1/README.md`

  ```text
  the pretrained (offline, fully bidirectional) audio encoder, fine-tuned to run
  **append-only**: each ~2 s audio block is encoded exactly once with a causal
  KV cache and a bounded 15 s attention window, and is never re-encoded. New
  ```

### G4 — yes

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/QuentinFuxa/Qwen3-ASR-causal/blob/89752586ca978d72773732422b81bf03eea2e5e2/README.md#L152-L152`

  ```text
  | Apple Silicon | `hf` (pure torch/MPS) | fp16 | measured: quality parity with CUDA bf16, RTF 0.116 |
  ```

- Source: source code. Read: 2026-12-07. URL:
  `https://github.com/QuentinFuxa/Qwen3-ASR-causal/blob/89752586ca978d72773732422b81bf03eea2e5e2/src/qwen3_asr_causal/asr.py#L314-L315`

  ```text
  elif getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
  device = "mps"
  ```

- Source: source code. Read: 2026-12-07. URL:
  `https://github.com/QuentinFuxa/Qwen3-ASR-causal/blob/89752586ca978d72773732422b81bf03eea2e5e2/src/qwen3_asr_causal/asr.py#L280-L281`

  ```text
  checkpoint_path = resolve_tower_checkpoint(self.tower_checkpoint)
  metadata = load_tower_checkpoint(self.model, checkpoint_path)
  ```

- Source: source code. Read: 2026-12-07. URL:
  `https://github.com/QuentinFuxa/Qwen3-ASR-causal/blob/89752586ca978d72773732422b81bf03eea2e5e2/src/qwen3_asr_causal/streamer.py#L263-L264`

  ```text
  def append_mel_chunk(self, chunk: Any, *, is_flush: bool = False) -> dict[str, Any]:
  cached, delta, self.state = self.model.append_audio_to_cache(chunk, self.state)
  ```

### G5 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/qfuxa/qwen3-asr-0.6b-streaming/blob/827e7ae1d4212cf3080440da728b4d063fd2eef1/README.md`

  ```text
  training/eval code and the experiment log are under
  `experiments/qwen3-causal/` in that repository.
  ```

- Source: source code. Read: 2026-12-07. URL:
  `https://github.com/QuentinFuxa/Qwen3-ASR-causal/blob/89752586ca978d72773732422b81bf03eea2e5e2/experiments/qwen3-causal/scripts/train_tower_distill.py#L4-L6`

  ```text
  Student = Qwen3-ASR audio tower executed under the streaming mask
  (bidirectional within blocks, causal across blocks, bounded left window),
  trained with the parallel forward from ``qwen3_streaming.tower_distill``
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/qfuxa/qwen3-asr-0.6b-streaming/blob/827e7ae1d4212cf3080440da728b4d063fd2eef1/README.md#L161`

  ```text
  in [Qwen3-ASR-causal](https://github.com/QuentinFuxa/Qwen3-ASR-causal);
  ```

- Source: repository README (owner repo linked from the card). Read: 2026-12-07. URL:
  `https://github.com/QuentinFuxa/Qwen3-ASR-causal/blob/89752586ca978d72773732422b81bf03eea2e5e2/README.md#L3-L4`

  ```text
  Standalone runtime for the causal streaming audio tower published at
  [qfuxa/qwen3-asr-0.6b-streaming](https://huggingface.co/qfuxa/qwen3-asr-0.6b-streaming).
  ```

### P1 — no

- Source: source code. Read: 2026-12-07. URL:
  `https://github.com/QuentinFuxa/Qwen3-ASR-causal/blob/89752586ca978d72773732422b81bf03eea2e5e2/src/qwen3_asr_causal/streamer.py#L3-L5`

  ```text
  ``CachedFullHypothesisStreamer`` appends finalized audio embeddings to a
  per-session cache, regenerates a greedy full-text hypothesis per chunk, and
  commits only stable word prefixes. ``SegmentedCachedFullHypothesisStreamer``
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/qfuxa/qwen3-asr-0.6b-streaming/blob/827e7ae1d4212cf3080440da728b4d063fd2eef1/README.md`

  ```text
  persists across updates) and lossless speculative re-decoding (the previous
  hypothesis is verified in one parallel pass), making the decoder side
  ```
