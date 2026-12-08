# mistralai-voxtral-mini-4b-realtime-2602

- Checkpoints: `mistralai/Voxtral-Mini-4B-Realtime-2602`
- Publisher: Mistral AI
- Family: Mistral AI Voxtral Realtime
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value   | Note                                                                                                                                                                                                                                                                                                                                                                                                                      |
| -------------------------- | ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G1 publicly available      | yes     | weights on Hugging Face, not gated (HF API gated=false); loaded by repo id in the card                                                                                                                                                                                                                                                                                                                                    |
| G2 license                 | yes     | Apache License 2.0 (model card: "licensed under the Apache 2.0 License")                                                                                                                                                                                                                                                                                                                                                  |
| G3 streaming               | yes     | realtime speech transcription (card)                                                                                                                                                                                                                                                                                                                                                                                      |
| G4 local streaming runtime | yes     | only third-party code (voxmlx, MLX) verified: it loads the model and streams chunk by chunk on MLX; the card's own recommended runtime (vLLM) is not an Apple Silicon runtime, and the card calls the ExecuTorch and community routes untested; weights.py loads this checkpoint (mistralai/Voxtral-Mini-4B-Realtime-2602, consolidated.safetensors) directly, although stream.py defaults to an mlx-community 6-bit repo |
| G5 fine-tuning path        | unclear | not verified: Mistral-published training code that trains Voxtral Realtime (checked: model card, technical report abstract, mistralai/mistral-finetune README at 0eb00045b34e37011b57aae85d87f546b332c2f8)                                                                                                                                                                                                                |
| P1 native streaming        | yes     | the card and paper describe a natively streaming model with a causal audio encoder; voxmlx feeds new audio once and decodes with a running cache                                                                                                                                                                                                                                                                          |

Commercial and redistribution terms: Apache 2.0 permits commercial use, modification and
redistribution with the license and notices kept, and grants a patent license. The card states the
model is for research and commercial use.

## Evidence

### G1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/mistralai/Voxtral-Mini-4B-Realtime-2602/blob/2769294da9567371363522aac9bbcfdd19447add/README.md`

  ```text
  model = VoxtralRealtimeForConditionalGeneration.from_pretrained(repo_id, device_map="auto")
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/mistralai/Voxtral-Mini-4B-Realtime-2602/blob/2769294da9567371363522aac9bbcfdd19447add/README.md`

  ```text
  ensuring flexibility for both research and commercial use.
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/mistralai/Voxtral-Mini-4B-Realtime-2602/blob/2769294da9567371363522aac9bbcfdd19447add/README.md`

  ```text
  This model is licensed under the [Apache 2.0 License]
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/mistralai/Voxtral-Mini-4B-Realtime-2602/blob/2769294da9567371363522aac9bbcfdd19447add/README.md`

  ```text
  Voxtral Mini 4B Realtime 2602 is a **multilingual, realtime speech-transcription model**
  ```

### G4 — yes

- Source: README (third-party). Read: 2026-12-07. URL:
  `https://github.com/awni/voxmlx/blob/e6d193e85e84e30f26e370c66973ce287b8a9d57/README.md#L3-L5`

  ```text
  Realtime speech-to-text with
  [Voxtral Mini Realtime](https://huggingface.co/mistralai/Voxtral-Mini-4B-Realtime-2602)
  in [MLX](https://github.com/ml-explore/mlx).
  ```

- Source: source code (third-party). Read: 2026-12-07. URL:
  `https://github.com/awni/voxmlx/blob/e6d193e85e84e30f26e370c66973ce287b8a9d57/voxmlx/stream.py#L22`

  ```text
      model, sp, config = load_model(model_path)
  ```

- Source: source code (third-party). Read: 2026-12-07. URL:
  `https://github.com/awni/voxmlx/blob/e6d193e85e84e30f26e370c66973ce287b8a9d57/voxmlx/stream.py#L189-L190`

  ```text
                  mel, audio_tail = log_mel_spectrogram_step(chunk, audio_tail)
                  new_embeds, conv1_tail, conv2_tail, encoder_cache, ds_buf = (
  ```

- Source: source code (third-party). Read: 2026-12-07. URL:
  `https://github.com/awni/voxmlx/blob/e6d193e85e84e30f26e370c66973ce287b8a9d57/voxmlx/stream.py#L249-L250`

  ```text
              # Decode new positions
              n_consumed, hit_eos = decode_steps(audio_embeds, n_decodable)
  ```

- Source: source code (third-party). Read: 2026-12-07. URL:
  `https://github.com/awni/voxmlx/blob/e6d193e85e84e30f26e370c66973ce287b8a9d57/voxmlx/weights.py#L12`

  ```text
  def download_model(model_id: str = "mistralai/Voxtral-Mini-4B-Realtime-2602") -> Path:
  ```

- Source: source code (third-party). Read: 2026-12-07. URL:
  `https://github.com/awni/voxmlx/blob/e6d193e85e84e30f26e370c66973ce287b8a9d57/voxmlx/weights.py#L128-L129`

  ```text
  def _load_original(model_path: Path) -> tuple[VoxtralRealtime, dict]:
      """Load a model in the original Mistral format (consolidated.safetensors + params.json)."""
  ```

- Source: source code (third-party). Read: 2026-12-07. URL:
  `https://github.com/awni/voxmlx/blob/e6d193e85e84e30f26e370c66973ce287b8a9d57/voxmlx/weights.py#L135`

  ```text
      weights = mx.load(str(model_path / "consolidated.safetensors"))
  ```

### G5 — unclear

- not verified: Mistral-published training code that trains Voxtral Realtime (checked: model card,
  technical report abstract, mistralai/mistral-finetune README at
  0eb00045b34e37011b57aae85d87f546b332c2f8).

### P1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/mistralai/Voxtral-Mini-4B-Realtime-2602/blob/2769294da9567371363522aac9bbcfdd19447add/README.md`

  ```text
  Built with a **natively streaming architecture** and a custom causal audio encoder
  ```

- Source: paper (publisher). URL: `https://arxiv.org/abs/2602.11298v3`. Read: 2026-12-07.

  ```text
  Unlike approaches that adapt offline models through chunking or sliding windows,
  ```

- Source: paper (publisher). URL: `https://arxiv.org/abs/2602.11298v3`. Read: 2026-12-07.

  ```text
  Voxtral Realtime is trained end-to-end for streaming, with explicit alignment between
  ```
