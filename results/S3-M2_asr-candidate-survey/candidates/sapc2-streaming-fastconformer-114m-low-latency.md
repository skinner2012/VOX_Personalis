# sapc2-streaming-fastconformer-114m-low-latency

- Checkpoints: `vanshnawander/sapc2-streaming-fastconformer-114m-low-latency`
- Publisher: vanshnawander (Hugging Face user)
- Family: vanshnawander NeMo FastConformer hybrid RNN-T/CTC, cache-aware streaming (114M)
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value   | Note                    |
| -------------------------- | ------- | ----------------------- |
| G1 publicly available      | yes     | see Notes               |
| G2 license                 | yes     | see Notes               |
| G3 streaming               | yes     | see Notes               |
| G4 local streaming runtime | yes     | see Notes               |
| G5 fine-tuning path        | unclear | not verified: see Notes |
| P1 native streaming        | yes     | see Notes               |

Commercial and redistribution terms: CC BY 4.0 allows commercial use, sharing and adaptation with
attribution; redistribution of the weights is allowed with attribution and a note of changes.

## Notes

- G1: `model.nemo` is in the repo and the repo is not gated (HF API: gated false); the resolve URL
  answers 302 to the CDN without login.
- G2: Card metadata `license: cc-by-4.0` (Creative Commons Attribution 4.0 International). No
  LICENSE file in the repo. Not checked: the terms of the SAPC training data and of the base
  model.
- G3: The card calls the model "truly streaming"; SAPC2 is the Speech Accessibility Project
  Challenge, Track 2 (streaming ASR for dysarthric speech). This is the low-latency operating
  point of one model; chunk 160 ms (`[70, 1]`) or 560 ms (`[70, 6]`). Its card adds that synthetic
  training speech came from TTS models partly fitted on SAPC Dev; that does not change any
  verdict.
- G4: PyTorch via NeMo `conformer_stream_step`; the NeMo example loads the .nemo file
  with `setup_model` (transcribe_utils.py L324-L326) onto a device chosen by `get_inference_device`;
  MPS is opt-in (`allow_mps` defaults to False), so the CPU path is what is counted. All G4 code
  lines are third-party (NVIDIA NeMo at commit c9b3e906). The card's own
  text cites the API but gives no macOS statement.
- G5: not verified: training or fine-tuning code published by the checkpoint's owner
  (vanshnawander). The card lists hyperparameters (AdamW, learning rate, EMA, delay penalty) but
  links no script or repository; the owner's HF account has no training-code repo (its
  sapc2-streaming-asr-models repo holds weights only) and its GitHub account has no SAPC2 or NeMo
  repository. NVIDIA NeMo's own trainer is not the owner's code.
- P1: Cache-aware streaming; the card describes greedy RNN-T decoding with true chunk-by-chunk
  streaming. Nothing in the card says the audio is decoded again.

## Evidence

### G1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/vanshnawander/sapc2-streaming-fastconformer-114m-low-latency/blob/b713c93a0c67d51e29be519557fdf261934126db/README.md`

  ```text
  path = hf_hub_download("vanshnawander/sapc2-streaming-fastconformer-114m-low-latency", "model.nemo")
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/vanshnawander/sapc2-streaming-fastconformer-114m-low-latency/blob/b713c93a0c67d51e29be519557fdf261934126db/README.md`

  ```text
  license: cc-by-4.0
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/vanshnawander/sapc2-streaming-fastconformer-114m-low-latency/blob/b713c93a0c67d51e29be519557fdf261934126db/README.md`

  ```text
  A **CPU-friendly, truly streaming** English ASR model for dysarthric and other atypical speech, built for
  Track 2 of the Speech Accessibility Project Challenge (SAPC2).
  ```

### G4 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/vanshnawander/sapc2-streaming-fastconformer-114m-low-latency/blob/b713c93a0c67d51e29be519557fdf261934126db/README.md`

  ```text
  For true streaming, feed audio chunk by chunk through NeMo's cache-aware streaming API
  (`conformer_stream_step`) with the same context size.
  ```

- Source: source code (third-party). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_cache_aware_streaming_infer.py#L167-L167`

  ```text
  allow_mps: bool = False  # allow to select MPS device (Apple Silicon M-series GPU)
  ```

- Source: source code (third-party). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_cache_aware_streaming_infer.py#L354-L354`

  ```text
  asr_model, model_name = setup_model(cfg=cfg, map_location=device)
  ```

- Source: source code (third-party). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_cache_aware_streaming_infer.py#L269-L270`

  ```text
  for step_num, (chunk_audio, chunk_lengths) in enumerate(streaming_buffer_iter):
  with torch.inference_mode():
  ```

- Source: source code (third-party). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_cache_aware_streaming_infer.py#L282-L284`

  ```text
  ) = asr_model.conformer_stream_step(
  processed_signal=chunk_audio,
  processed_signal_length=chunk_lengths,
  ```

- Source: source code (third-party). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/parts/utils/transcribe_utils.py#L324-L326`

  ```text
          asr_model = imported_class.restore_from(
              restore_path=cfg.model_path,
              map_location=map_location,
  ```

### G5 — unclear

- not verified: training or fine-tuning code published by the checkpoint's owner (vanshnawander).
  The card lists hyperparameters (AdamW, learning rate, EMA, delay penalty) but links no script or
  repository; the owner's HF account has no training-code repo (its sapc2-streaming-asr-models
  repo holds weights only) and its GitHub account has no SAPC2 or NeMo repository. NVIDIA NeMo's
  own trainer is not the owner's code.

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/vanshnawander/sapc2-streaming-fastconformer-114m-low-latency/blob/b713c93a0c67d51e29be519557fdf261934126db/README.md`

  ```text
  - **Base model:** `nvidia/stt_en_fastconformer_hybrid_large_streaming_multi`, fine-tuned on SAPC Train.
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/vanshnawander/sapc2-streaming-fastconformer-114m-low-latency/blob/b713c93a0c67d51e29be519557fdf261934126db/README.md`

  ```text
  No training or evaluation data is distributed with this model.
  ```

### P1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/vanshnawander/sapc2-streaming-fastconformer-114m-low-latency/blob/b713c93a0c67d51e29be519557fdf261934126db/README.md`

  ```text
  - Architecture: NeMo FastConformer hybrid RNN-T/CTC, 114M parameters, cache-aware streaming
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/vanshnawander/sapc2-streaming-fastconformer-114m-low-latency/blob/b713c93a0c67d51e29be519557fdf261934126db/README.md`

  ```text
  Greedy RNN-T decoding, true chunk-by-chunk streaming.
  ```
