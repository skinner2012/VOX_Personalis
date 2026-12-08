# nvidia-nemotron-speech-streaming-en

- Checkpoints: `nvidia/nemotron-speech-streaming-en-0.6b`
- Publisher: NVIDIA
- Family: NVIDIA cache-aware FastConformer
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value | Note                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| -------------------------- | ----- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G1 publicly available      | yes   | Weights public, not gated or private at pinned revision; files include model.safetensors, .nemo, q8_0 GGUF.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| G2 license                 | yes   | NVIDIA Open Model License Agreement, version release date 2025-10-24 (HF license: other / nvidia-open-model-license). Perpetual, worldwide, non-exclusive, no-charge, royalty-free, revocable license to use and create derivative works; you own your Derivative Models. Conditions: terminates on patent suit or bypassing a Guardrail; use must follow NVIDIA Trustworthy AI terms; NVIDIA may update the Agreement (comply or stop use). Private use of fine-tuned weights is allowed.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| G3 streaming               | yes   | Cache-aware FastConformer-RNNT, chunk sizes 80/160/560/1120 ms chosen at inference.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| G4 local streaming runtime | yes   | NVIDIA NeMo-Speech.cpp v0.3.1 (commit abb0523d): lists this model, streams it in 160 ms chunks (`--stream`/`--live`); installer picks Metal on Apple Silicon, CPU archive also exists. Docs do not benchmark this model on an Apple chip.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| G5 fine-tuning path        | yes   | One rule for every NeMo record: G5 is yes when (1) the owner's card or docs point to NeMo for training or fine-tuning this model and (2) NeMo's `speech_to_text_finetune.py` supports the model's class and keeps the checkpoint's own encoder config, or an owner recipe trains this architecture in that streaming config. Here: (1) the card says to use NeMo to train or fine-tune (L295) and loads the model with `ASRModel` (L307); (2) The script's docstring says it fine-tunes a model "of any instance type" without changing its core architecture (L17-L18) and restores the checkpoint with `ASRModel.restore_from` (L93) or `ASRModel.from_pretrained` (L100), so the cache-aware att_context saved in the checkpoint is kept (NeMo commit c9b3e90). The owner's EOU README also fine-tunes this checkpoint with `++init_from_nemo_model` and `att_context_size=[70,1]`. The cache-aware yaml cited below is a from-scratch config for a ~115M sibling (17 layers), context only. |
| P1 native streaming        | yes   | Card says only new audio chunks are processed with cached encoder state, no overlapping computation. Nothing in the card describes re-decoding the audio for final text.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |

Commercial and redistribution terms: commercial use allowed ("Models are commercially usable");
Derivative Models may be
created and distributed, with a copy of the Agreement and the Notice text
"Licensed by NVIDIA Corporation under the NVIDIA Open Model License" when distributing the Model.

## Evidence

### G1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b/blob/ebe59e5a817142986528bbbee5dba8db7b38ed50/README.md`

  ```text
  hf download nvidia/nemotron-speech-streaming-en-0.6b \
  ```

- Source: API JSON (publisher repo, Hugging Face). Read: 2026-12-07. URL:
  `https://huggingface.co/api/models/nvidia/nemotron-speech-streaming-en-0.6b/revision/ebe59e5a817142986528bbbee5dba8db7b38ed50`

  ```text
  "gated":false,
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b/blob/ebe59e5a817142986528bbbee5dba8db7b38ed50/README.md`

  ```text
  license: other
  license_name: nvidia-open-model-license
  ```

- Source: license text (publisher). Read: 2026-12-07. URL:
  `http://web.archive.org/web/20261203011140/https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/`

  ```text
  Models are commercially usable.
  You are free to create and distribute Derivative Models.
  ```

- Source: license text (publisher). Read: 2026-12-07. URL:
  `http://web.archive.org/web/20261203011140/https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/`

  ```text
  Version Release Date: October 24, 2025
  ```

- Source: license text (publisher). Read: 2026-12-07. URL:
  `http://web.archive.org/web/20261203011140/https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/`

  ```text
  perpetual, worldwide, non-exclusive, no-charge, royalty-free, revocable
  ```

- Source: license text (publisher). Read: 2026-12-07. URL:
  `http://web.archive.org/web/20261203011140/https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/`

  ```text
  You are and will be the owner of Your Derivative Models.
  ```

- Source: license text (publisher). Read: 2026-12-07. URL:
  `http://web.archive.org/web/20261203011140/https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/`

  ```text
  You may reproduce and distribute copies of the Model or Derivative Models thereof
  ```

- Source: license text (publisher). Read: 2026-12-07. URL:
  `http://web.archive.org/web/20261203011140/https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/`

  ```text
  Licensed by NVIDIA Corporation under the NVIDIA Open Model License
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b/blob/ebe59e5a817142986528bbbee5dba8db7b38ed50/README.md`

  ```text
  enables continuous transcription by processing only new audio chunks
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b/blob/ebe59e5a817142986528bbbee5dba8db7b38ed50/README.md`

  ```text
  * [70, 13]: Chunk size = 14 (14 × 80ms = 1.12s)
  ```

### G4 — yes

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/docs/asr/models.md#L44-L44`

  ```text
  English FastConformer-RNNT for whole-file or cache-aware streaming inference.
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/README.md#L35-L35`

  ```text
  Streaming speech recognition with Nemotron Speech Streaming 0.6B (Q8_0), 160 ms chunks:
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/docs/cli.md#L63-L64`

  ```text
  default. Add `--stream` to feed a recorded WAV through the streaming recognizer
  in 160 ms input chunks. `--live` also uses the streaming recognizer.
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/docs/install.md#L165-L166`

  ```text
  On Apple Silicon, automatic selection installs `macos-aarch64-metal`; pass
  `--backend cpu` to install the smaller `macos-aarch64-cpu` archive.
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/docs/build.md#L68-L69`

  ```text
  - Metal builds require macOS on Apple Silicon and the Xcode Command Line Tools;
    no separate Metal SDK is needed.
  ```

### G5 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b/blob/ebe59e5a817142986528bbbee5dba8db7b38ed50/README.md`

  ```text
  To train, fine-tune or perform inference with this model, you will need to install
  ```

- Source: configuration file (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/conf/fastconformer/cache_aware_streaming/fastconformer_transducer_bpe_streaming.yaml#L1-L1`

  ```text
  default values for training a cache-aware streaming FastConformer-Transducer ASR model
  ```

- Source: configuration file (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/conf/fastconformer/cache_aware_streaming/fastconformer_transducer_bpe_streaming.yaml#L113-L114`

  ```text
  att_context_size: [70, 13] # -1 means unlimited context
      att_context_style: chunked_limited # regular or chunked_limited
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/speech_to_text_finetune.py#L18-L18`

  ```text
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

- Source: configuration file (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/conf/fastconformer/cache_aware_streaming/fastconformer_transducer_bpe_streaming.yaml#L1-L1`

  ```text
  # It contains the default values for training a cache-aware streaming FastConformer-Transducer ASR model, large size (~115M) with sub-word encoding.
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b/blob/ebe59e5a817142986528bbbee5dba8db7b38ed50/README.md#L307`

  ```text
  asr_model = nemo_asr.models.ASRModel.from_pretrained(model_name="nvidia/nemotron-speech-streaming-en-0.6b")
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/speech_to_text_finetune.py#L17-L18`

  ```text
  This script can used to fine-tune a speech-to-text model of any instance type when users want to
  fine-tune an existing model without changing its core architecture but may change the tokenizer.
  ```

- Source: official documentation (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/README.md#L5-L5`

  ```text
  We use [Nemotron-Speech-Streaming-En-0.6b](https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b) as an example of pretrained ASR model.
  ```

- Source: official documentation (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/README.md#L248-L248`

  ```text
  model.encoder.att_context_size="[70,1]" \
  ```

### P1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b/blob/ebe59e5a817142986528bbbee5dba8db7b38ed50/README.md`

  ```text
  there are no overlapping computations; each processed frame is strictly non-overlapping.
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b/blob/ebe59e5a817142986528bbbee5dba8db7b38ed50/README.md`

  ```text
  This allows it to process only new audio chunks while reusing cached encoder context
  ```

## Ranking attributes

Checked 2026-12-08 (T5). A2 uses the definition of the author's ruling of 2026-12-08 (ticket commit
b28e830).

| Attribute                                 | Value      | Note                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| ----------------------------------------- | ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A1 parameter-efficient fine-tuning        | yes        | Not the same checkpoint as A2: PEFT (this value) and export (A2) do not hold together. NeMo adapters cannot be merged (not documented) and NeMo-Speech.cpp has no adapter code, so only a full fine-tune reaches the Mac runtime. The owner's NeMo code gives the Conformer encoder adapters (ASRAdapterModelMixin, ConformerEncoderAdapter, linear and attention adapters; `train_asr_adapter.py` freezes everything and trains only the adapters). The adapters sit inside every ConformerLayer, whose forward takes cache_last_channel and cache_last_time, so they run in the cache-aware path. An adapted .nemo is restored with its adapters by `restore_from`, which the cache-aware streaming script uses. NeMo ASR has no LoRA for these classes (LoRA exists only under speechlm2). Class: neither card nor NeMo names it; NeMo's EOU recipe fine-tunes this checkpoint and accepts only EncDecRNNTBPEModel or EncDecHybridRNNTCTCBPEModel (L203), so it is the RNNT class, which has the adapter mixin. Deployment: NeMo-Speech.cpp (this record's G4 runtime) has no adapter code (absence check in v0.3.1 conversion/asr.py, docs/model-conversion.md, docs/asr/models.md and src/asr), so an adapter-tuned model would need merging or a full fine-tune to reach it. Merging adapters into base weights is not documented in NeMo's adapter docs, examples or mixins (searched docs/source/core/adapters, examples/asr/asr_adapters, tutorials/asr/asr_adapters, adapter_mixins.py for 'merge'; only output-merge strategies found); the linear adapter is a residual block, so a merge is not a plain weight add. |
| A2 export to a Mac runtime without Python | yes        | Not the same checkpoint as A1: PEFT (A1) and export (this value) do not hold together. NeMo adapters cannot be merged (not documented) and NeMo-Speech.cpp has no adapter code, so only a full fine-tune reaches the Mac runtime. NeMo-Speech.cpp v0.3.1 (NVIDIA): `convert_model.py` takes a local .nemo (so a full fine-tune of this checkpoint), writes a GGUF with cache_supported, and the runtime streams it (`--stream`, 160 ms chunks, live microphone) on Apple Silicon (Metal). Only a full fine-tune: the converter has no adapter handling, so adapters are neither merged nor run. Export coverage: the documented export path is for a full fine-tune; none of the sources fetched export an adapter-tuned checkpoint (no adapter handling, no merge step).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| A3 decoder type                           | transducer | Card names a cache-aware FastConformer with an RNNT decoder; no second head.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| A4 parameter count                        | 600M       | Card badge and network-architecture list give 600M parameters.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| A5 punctuation and capitalization         | yes        | Card states the output has punctuation and capitalization.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |

A2 under the definition first committed (export to the runtime the G4 verdict cites): yes. Same
path: the record's G4 runtime is NeMo-Speech.cpp, which converts a local .nemo.

## Ranking attributes evidence

### A1 — yes

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/parts/mixins/asr_adapter_mixins.py#L25-L25`

  ```text
      """ASR Adapter Mixin that can augment any Encoder module with Adapter module support.
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/models/rnnt_models.py#L62-L62`

  ```text
  class EncDecRNNTModel(ASRModel, ASRModuleMixin, RNNTRestartMixin, ExportableEncDecModel, ASRTranscriptionMixin):
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/parts/mixins/mixins.py#L499-L499`

  ```text
  class ASRModuleMixin(ASRAdapterModelMixin):
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/models/rnnt_models.py#L154-L155`

  ```text
          # Setup encoder adapters (from ASRAdapterModelMixin)
          self.setup_adapters()
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/modules/conformer_encoder.py#L1769-L1770`

  ```text
  class ConformerEncoderAdapter(ConformerEncoder, adapter_mixins.AdapterModuleMixin):
      """This class inherits from ConformerEncoder and wraps the adapter mixin class."""
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/modules/conformer_encoder.py#L1952-L1953`

  ```text
  if adapter_mixins.get_registered_adapter(ConformerEncoder) is None:
      adapter_mixins.register_adapter(base_class=ConformerEncoder, adapter_class=ConformerEncoderAdapter)
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/parts/submodules/conformer_modules.py#L247-L247`

  ```text
      def forward(self, x, att_mask=None, pos_emb=None, pad_mask=None, cache_last_channel=None, cache_last_time=None):
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/parts/submodules/conformer_modules.py#L306-L307`

  ```text
          if self.is_adapter_available():
              # Call the adapters
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_adapters/train_asr_adapter.py#L229-L230`

  ```text
      # Then, Unfreeze just the adapter weights that were enabled above (no part of encoder/decoder/joint/etc)
      model.unfreeze_enabled_adapters()
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/parts/mixins/asr_adapter_mixins.py#L50-L51`

  ```text
          Utility method that is called in the ASR ModelPT-implementation constructor, so as to restore any
          adapters that were previously added.
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_cache_aware_streaming_infer.py#L131-L131`

  ```text
      model_path: Optional[str] = None  # Path to a .nemo file
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/parts/utils/transcribe_utils.py#L319-L320`

  ```text
          # restore model from .nemo file path
          model_cfg = ASRModel.restore_from(restore_path=cfg.model_path, return_config=True)
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/speech_to_text_rnnt_eou_train.py#L203-L203`

  ```text
      if not isinstance(pretrained_model, (EncDecRNNTBPEModel, EncDecHybridRNNTCTCBPEModel)):
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/README.md#L3-L3`

  ```text
  This tutorial shows how to finetune a streaming ASR model (e.g., [nvidia/nemotron-speech-streaming-en-0.6b](https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b)) for integrated EOU detection (e.g., [nvidia/parakeet_realtime_eou_120m-v1](https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1)).
  ```

### A2 — yes

- Source: official documentation (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/docs/model-conversion.md#L24-L25`

  ```text
  `SOURCE` may be a local `.nemo` archive, an extracted NeMo checkpoint, a local
  Hugging Face model directory, or a repository ID. Architecture detection and
  ```

- Source: official documentation (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/docs/asr/models.md#L79-L80`

  ```text
  Use the root [`convert_model.py`](../../convert_model.py) converter for a custom
  checkpoint or alternate quantization. Follow the [model conversion
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/conversion/asr.py#L6-L8`

  ```text
  Handles both architectures:
      * FastConformer-CTC (e.g. nvidia/parakeet-ctc-1.1b)
      * FastConformer-RNNT cache-aware (e.g. nvidia/nemotron-speech-streaming-en-0.6b)
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/conversion/asr.py#L574-L574`

  ```text
          gw.add_bool(KEY_ENC_CACHE_SUPPORTED, cache_supported)
  ```

- Source: official documentation (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/docs/asr/models.md#L44-L44`

  ```text
  English FastConformer-RNNT for whole-file or cache-aware streaming inference.
  ```

- Source: official documentation (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/README.md#L35-L35`

  ```text
  Streaming speech recognition with Nemotron Speech Streaming 0.6B (Q8_0), 160 ms chunks:
  ```

- Source: official documentation (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/docs/model-conversion.md#L8-L9`

  ```text
  The converters are Python source tools and are not included in the native
  release archives; the C++ runtime itself does not require Python.
  ```

- Source: official documentation (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/docs/asr/models.md#L12-L13`

  ```text
  `nemotron-3.5` is the default when `--model` is omitted. A short name, full
  repository ID, or existing local GGUF path can be passed to `--model`.
  ```

- Source: official documentation (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/README.md#L62`

  ```text
  On Linux or macOS, run:
  ```

### A3 — transducer

- Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b/blob/ebe59e5a817142986528bbbee5dba8db7b38ed50/README.md#L257`

  ```text
  **Architecture Type:** FastConformer-CacheAware-RNNT
  ```

### A4 — 600M

- Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b/blob/ebe59e5a817142986528bbbee5dba8db7b38ed50/README.md#L269`

  ```text
  - Parameters: 600M
  ```

### A5 — yes

- Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b/blob/ebe59e5a817142986528bbbee5dba8db7b38ed50/README.md#L200`

  ```text
  * **Punctuation & Capitalization:** Built-in support for punctuation and capitalization in output text
  ```

### A2 (first definition) — yes

- Source: official documentation (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/docs/model-conversion.md#L24-L25`

  ```text
  `SOURCE` may be a local `.nemo` archive, an extracted NeMo checkpoint, a local
  Hugging Face model directory, or a repository ID. Architecture detection and
  ```

- Source: official documentation (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/docs/asr/models.md#L79-L80`

  ```text
  Use the root [`convert_model.py`](../../convert_model.py) converter for a custom
  checkpoint or alternate quantization. Follow the [model conversion
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/conversion/asr.py#L6-L8`

  ```text
  Handles both architectures:
      * FastConformer-CTC (e.g. nvidia/parakeet-ctc-1.1b)
      * FastConformer-RNNT cache-aware (e.g. nvidia/nemotron-speech-streaming-en-0.6b)
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/conversion/asr.py#L574-L574`

  ```text
          gw.add_bool(KEY_ENC_CACHE_SUPPORTED, cache_supported)
  ```

- Source: official documentation (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/docs/asr/models.md#L44-L44`

  ```text
  English FastConformer-RNNT for whole-file or cache-aware streaming inference.
  ```

- Source: official documentation (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/README.md#L35-L35`

  ```text
  Streaming speech recognition with Nemotron Speech Streaming 0.6B (Q8_0), 160 ms chunks:
  ```
