# nvidia-stt-en-fastconformer-hybrid-medium-streaming-80ms-pc

- Checkpoints: `nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc`
- Publisher: NVIDIA
- Family: NVIDIA cache-aware FastConformer
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value | Note                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| -------------------------- | ----- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G1 publicly available      | yes   | Hugging Face API shows `gated: false` for revision `915199e407dab61188ead46b7d8fd05596ea77f1`; the card loads it with `from_pretrained`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| G2 license                 | yes   | CC-BY-4.0 (Creative Commons Attribution 4.0 International). The card: ready for commercial and non-commercial use. The license grants reproduce, Share and Adapted Material, so fine-tuning and private use are allowed.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| G3 streaming               | yes   | Cache-aware streaming, look-ahead 80 ms, RNNT (default) or CTC decoder.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| G4 local streaming runtime | yes   | NVIDIA NeMo's own cache-aware streaming script uses CUDA if present, MPS only when `allow_mps` is set (default False; MPS is marked experimental in NeMo), otherwise CPU, so a Mac runs on CPU unless the flag is set, and feeds audio chunk by chunk with encoder caches; its docstring says it works for models trained in streaming mode, which this card states. The script reads a file (a simulation); this card does not name the script. NeMo-Speech.cpp (commit abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8) lists only Nemotron and Parakeet in docs/asr/models.md; not counted. sherpa-onnx lead not used. NeMo's CI job `test-installs-macos` installs NeMo on `macos-latest`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| G5 fine-tuning path        | yes   | One rule for every NeMo record: G5 is yes when (1) the owner's card or docs point to NeMo for training or fine-tuning this model and (2) NeMo's `speech_to_text_finetune.py` supports the model's class and keeps the checkpoint's own encoder config, or an owner recipe trains this architecture in that streaming config. Here: (1) the card says the checkpoint can be used for fine-tuning on another dataset (L144) and that it was trained with the NeMo example script `speech_to_text_hybrid_rnnt_ctc_bpe.py` (L183); the card's sentence "To train, fine-tune or play with the model" sits inside an HTML comment (L106-L113), is not rendered, and is not used; (2) the card loads the class `EncDecHybridRNNTCTCBPEModel`, and the script's docstring says it fine-tunes a model "of any instance type" without changing its core architecture (L17-L18) and restores the checkpoint with `ASRModel.restore_from` (L93) or `ASRModel.from_pretrained` (L100), so the cache-aware att_context saved in the checkpoint is kept (NeMo commit c9b3e90). The published streaming yaml is the large 115M config, not this 32M checkpoint's, so the link rests on the card lines and the architecture-preserving script. |
| P1 native streaming        | yes   | Each chunk goes through the encoder once with carried caches and previous hypotheses. No re-decode of earlier audio is shown.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |

Commercial and redistribution terms: CC-BY-4.0 allows commercial use and redistribution of the
weights and adaptations, with attribution. The card says the model is ready for commercial and
non-commercial use.

## Evidence

### G1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc/blob/915199e407dab61188ead46b7d8fd05596ea77f1/README.md#L144`

  ```text
  The model is available for use in the NeMo toolkit [3], and can be used as a pre-trained checkpoint for inference or for fine-tuning on another dataset.
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc/blob/915199e407dab61188ead46b7d8fd05596ea77f1/README.md#L94`

  ```text
  License to use this model is covered by the [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/).
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc/blob/915199e407dab61188ead46b7d8fd05596ea77f1/README.md#L90`

  ```text
  This model is ready for commercial and non-commercial use.
  ```

- Source: license text (publisher of the license). Read: 2026-12-07. URL:
  `https://creativecommons.org/licenses/by/4.0/legalcode.txt#L145`

  ```text
  b. produce, reproduce, and Share Adapted Material.
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc/blob/915199e407dab61188ead46b7d8fd05596ea77f1/README.md#L86`

  ```text
  The model is trained for streaming ASR with look-ahead of 80ms which be used for very low-latency streaming applications and has two losses: Transducer (default) and CTC.
  ```

### G4 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc/blob/915199e407dab61188ead46b7d8fd05596ea77f1/README.md#L117`

  ```text
  The model is cache-aware versions of Hybrid FastConfomer which are trained for streaming ASR.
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
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/docs/source/asr/asr_checkpoints.rst#L214-L214`

  ```text
  * - `stt_en_fastconformer_hybrid_medium_streaming_80ms_pc <https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc>`__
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
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc/blob/915199e407dab61188ead46b7d8fd05596ea77f1/README.md#L150`

  ```text
  asr_model = nemo_asr.models.EncDecHybridRNNTCTCBPEModel.from_pretrained
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc/blob/915199e407dab61188ead46b7d8fd05596ea77f1/README.md#L144`

  ```text
  can be used as a pre-trained checkpoint for inference or for fine-tuning on another dataset.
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

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc/blob/915199e407dab61188ead46b7d8fd05596ea77f1/README.md#L183`

  ```text
  Model is trained with this [example script](https://github.com/NVIDIA/NeMo/blob/main/examples/asr/asr_hybrid_transducer_ctc/speech_to_text_hybrid_rnnt_ctc_bpe.py).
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
