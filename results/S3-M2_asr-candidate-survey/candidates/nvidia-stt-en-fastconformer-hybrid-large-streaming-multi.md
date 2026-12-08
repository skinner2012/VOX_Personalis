# nvidia-stt-en-fastconformer-hybrid-large-streaming-multi

- Checkpoints: `nvidia/stt_en_fastconformer_hybrid_large_streaming_multi`
- Publisher: NVIDIA
- Family: NVIDIA cache-aware FastConformer
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value | Note                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| -------------------------- | ----- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G1 publicly available      | yes   | Hugging Face API shows `gated: false` for revision `ae98143333690bd7ced4bc8ec16769bcb8918374`; the card loads it with `from_pretrained`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| G2 license                 | yes   | CC-BY-4.0 (Creative Commons Attribution 4.0 International, the license named in the card front matter; the card has no separate license section). Grants reproduce, Share and Adapted Material, so fine-tuning and private use are allowed.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| G3 streaming               | yes   | Cache-aware streaming with look-ahead 0 / 80 / 480 / 1040 ms.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| G4 local streaming runtime | yes   | NVIDIA NeMo's own cache-aware streaming script uses CUDA if present, MPS only when `allow_mps` is set (default False; MPS is marked experimental in NeMo), otherwise CPU, so a Mac runs on CPU unless the flag is set, and feeds the audio chunk by chunk with encoder caches. The card names this script for these models. The script reads a file (a simulation); a live microphone loop is not provided there. NeMo-Speech.cpp (NVIDIA, commit abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8) lists only Nemotron and Parakeet models in docs/asr/models.md; it is not counted. sherpa-onnx lead not used (G4 settled without it). NeMo's CI job `test-installs-macos` installs NeMo on `macos-latest`.                                                                                                                                                                                    |
| G5 fine-tuning path        | yes   | One rule for every NeMo record: G5 is yes when (1) the owner's card or docs point to NeMo for training or fine-tuning this model and (2) NeMo's `speech_to_text_finetune.py` supports the model's class and keeps the checkpoint's own encoder config, or an owner recipe trains this architecture in that streaming config. Here: (1) the card says the checkpoint can be fine-tuned and links the training script and the cache-aware base config (`att_context_style: chunked_limited`, large 115M); the card loads the class `EncDecHybridRNNTCTCBPEModel`; (2) The script's docstring says it fine-tunes a model "of any instance type" without changing its core architecture (L17-L18) and restores the checkpoint with `ASRModel.restore_from` (L93) or `ASRModel.from_pretrained` (L100), so the cache-aware att_context saved in the checkpoint is kept (NeMo commit c9b3e90). |
| P1 native streaming        | yes   | Each chunk goes through the encoder once with carried caches and previous hypotheses; the script's own comparison with offline mode is optional. No re-decode of earlier audio is shown.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |

Commercial and redistribution terms: CC-BY-4.0 allows commercial use and redistribution of the
weights and adaptations, with attribution.

## Evidence

### G1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_large_streaming_multi/blob/ae98143333690bd7ced4bc8ec16769bcb8918374/README.md#L130`

  ```text
  The model is available for use in the NeMo toolkit [3], and can be used as a pre-trained checkpoint for streaming or for fine-tuning on another dataset.
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_large_streaming_multi/blob/ae98143333690bd7ced4bc8ec16769bcb8918374/README.md#L30`

  ```text
  license: cc-by-4.0
  ```

- Source: license text (publisher of the license). Read: 2026-12-07. URL:
  `https://creativecommons.org/licenses/by/4.0/legalcode.txt#L145`

  ```text
  b. produce, reproduce, and Share Adapted Material.
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_large_streaming_multi/blob/ae98143333690bd7ced4bc8ec16769bcb8918374/README.md#L68`

  ```text
  These models are trained for streaming ASR, which be used for streaming applications with a variety of latencies (0ms, 80ms, 480s, 1040ms).
  ```

### G4 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_large_streaming_multi/blob/ae98143333690bd7ced4bc8ec16769bcb8918374/README.md#L139`

  ```text
  You may use this script to simulate streaming ASR with these models: [cache-aware streaming simulation](https://github.com/NVIDIA/NeMo/blob/main/examples/asr/asr_cache_aware_streaming/speech_to_text_cache_aware_streaming_infer.py).
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_cache_aware_streaming_infer.py#L167-L167`

  ```text
  allow_mps: bool = False  # allow to select MPS device (Apple Silicon M-series GPU)
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/parts/utils/transcribe_utils.py#L61-L61`

  ```text
  """Get best available inference device. Preference: CUDA -> MPS -> CPU"""
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_cache_aware_streaming_infer.py#L282-L284`

  ```text
  ) = asr_model.conformer_stream_step(
  processed_signal=chunk_audio,
  processed_signal_length=chunk_lengths,
  ```

- Source: official documentation (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/docs/source/asr/asr_checkpoints.rst#L184-L184`

  ```text
  Cache-aware models for real-time / low-latency inference.
  ```

- Source: official documentation (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/docs/source/asr/asr_checkpoints.rst#L209-L209`

  ```text
  * - `stt_en_fastconformer_hybrid_large_streaming_multi <https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_large_streaming_multi>`__
  ```

- Source: official documentation (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/docs/source/asr/featured_models.rst#L83-L83`

  ```text
  * Simulation script: ``examples/asr/asr_cache_aware_streaming/speech_to_text_cache_aware_streaming_infer.py``
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_cache_aware_streaming_infer.py#L329-L329`

  ```text
  device = get_inference_device(cuda=cfg.cuda, allow_mps=cfg.allow_mps)
  ```

- Source: source code (publisher, NeMo CI). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/.github/workflows/install-test.yml#L22-L22`

  ```text
  os: [macos-latest]
  ```

### G5 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_large_streaming_multi/blob/ae98143333690bd7ced4bc8ec16769bcb8918374/README.md#L89`

  ```text
  These model are trained with this [example script](https://github.com/NVIDIA/NeMo/blob/main/examples/asr/asr_hybrid_transducer_ctc/speech_to_text_hybrid_rnnt_ctc_bpe.py) and this [base config](https://github.com/NVIDIA/NeMo/blob/main/examples/asr/conf/fastconformer/hybrid_cache_aware_streaming/fastconformer_hybrid_transducer_ctc_bpe_streaming.yaml).
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/conf/fastconformer/hybrid_cache_aware_streaming/fastconformer_hybrid_transducer_ctc_bpe_streaming.yaml#L119-L119`

  ```text
  att_context_style: chunked_limited # regular or chunked_limited
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_hybrid_transducer_ctc/speech_to_text_hybrid_rnnt_ctc_bpe.py#L83-L83`

  ```text
  asr_model.maybe_init_from_pretrained_checkpoint(cfg)
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_large_streaming_multi/blob/ae98143333690bd7ced4bc8ec16769bcb8918374/README.md#L130`

  ```text
  The model is available for use in the NeMo toolkit [3], and can be used as a pre-trained checkpoint for streaming or for fine-tuning on another dataset.
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_large_streaming_multi/blob/ae98143333690bd7ced4bc8ec16769bcb8918374/README.md#L155`

  ```text
  asr_model = nemo_asr.models.EncDecHybridRNNTCTCBPEModel.from_pretrained
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/speech_to_text_finetune.py#L17-L18`

  ```text
  This script can used to fine-tune a speech-to-text model of any instance type when users want to
  fine-tune an existing model without changing its core architecture but may change the tokenizer.
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/speech_to_text_finetune.py#L93-L93`

  ```text
  asr_model = ASRModel.restore_from(restore_path=nemo_model_path)
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/speech_to_text_finetune.py#L100-L100`

  ```text
  asr_model = ASRModel.from_pretrained(model_name=pretrained_name)
  ```

### P1 — yes

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_cache_aware_streaming_infer.py#L17-L17`

  ```text
  This script can be used to simulate cache-aware streaming for ASR models.
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_cache_aware_streaming_infer.py#L282-L284`

  ```text
  ) = asr_model.conformer_stream_step(
  processed_signal=chunk_audio,
  processed_signal_length=chunk_lengths,
  ```
