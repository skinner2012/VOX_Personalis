# nvidia-parakeet-realtime-eou-120m-v1

- Checkpoints: `nvidia/parakeet_realtime_eou_120m-v1`
- Publisher: NVIDIA
- Family: NVIDIA cache-aware FastConformer
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value | Note                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| -------------------------- | ----- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G1 publicly available      | yes   | Public repo, not gated; `.nemo` file and `from_pretrained` in the card.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| G2 license                 | yes   | NVIDIA Open Model License Agreement (Version Release Date: October 24, 2025): perpetual, worldwide, non-exclusive, no-charge, royalty-free, revocable license to use, create derivative works of and distribute the Model; licensee owns its Derivative Models. Ends on copyright/patent suits or on bypassing a Guardrail; NVIDIA may update the terms; as-is. Fine-tuning and private use allowed                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| G3 streaming               | yes   | Card: streaming ASR with EOU detection, latency 80 to 160 ms.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| G4 local streaming runtime | yes   | Owner's cache-aware streaming script feeds audio chunk by chunk; runs on CPU, MPS is a config flag (off by default). The card lists only Linux and NVIDIA GPUs; no Apple Silicon run documented. By default the model stops emitting tokens after the first `<EOU>`; continuous dictation needs `restart_after_tokens` set to `<EOU>` and `<EOB>` in the streaming script.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| G5 fine-tuning path        | yes   | One rule for every NeMo record: G5 is yes when (1) the owner's card or docs point to NeMo for training or fine-tuning this model and (2) NeMo's `speech_to_text_finetune.py` supports the model's class and keeps the checkpoint's own encoder config, or an owner recipe trains this architecture in that streaming config. Here (recipe branch): (1) the owner's NeMo EOU README names this checkpoint as the example result; (2) the README's training command runs `speech_to_text_rnnt_eou_train.py` with `++init_from_nemo_model` and `att_context_size=[70,1]`, but it sets `CONFIG_NAME=fastconformer_transducer_bpe_streaming_xlarge` and starts from nemotron-0.6b (L231, L242); it never names the 17-layer `_large.yaml`. The tie to this checkpoint is three lines: the README L3 "(e.g., [nvidia/parakeet_realtime_eou_120m-v1]", the `_large.yaml` header "large size (~120M)" (L1) and card L65 "17 encoder layers (attention context = [70,1])". The card itself has no training sentence (it only says to install NeMo and loads the model with `ASRModel`, L116), so condition (a) rests on the README line. The tutorial starts from another base model, and the training manifests need `sou_time` and `eou_time` labels (an EOU manifest), which plain transcript data lacks. |
| P1 native streaming        | yes   | Cache-aware streaming FastConformer; each frame processed once.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |

Commercial and redistribution terms: commercial use allowed ("Models are commercially usable");
redistribution of the Model or Derivative Models allowed if recipients get the agreement and the
notice "Licensed by NVIDIA Corporation under the NVIDIA Open Model License"; licensee may add its
own terms to its modifications.

## Evidence

### G1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/blob/a7e2b4629593dce0ec19f600e00e9904353fda2d/README.md`

  ```text
  ASRModel.from_pretrained(model_name="nvidia/parakeet_realtime_eou_120m-v1")
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/blob/a7e2b4629593dce0ec19f600e00e9904353fda2d/README.md`

  ```text
  [NVIDIA Open Model License](https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/) <br>
  ```

- Source: license text (publisher; Wayback snapshot of 2026-12-03, version released 2025-10-24).
  Read: 2026-12-07. URL:
  `http://web.archive.org/web/20261203011140/https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/`

  ```text
  Models are commercially usable.
  ```

- Source: license text (publisher; Wayback snapshot of 2026-12-03, version released 2025-10-24).
  Read: 2026-12-07. URL:
  `http://web.archive.org/web/20261203011140/https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/`

  ```text
  You are free to create and distribute Derivative Models.
  ```

- Source: license text (publisher; Wayback snapshot of 2026-12-03, version released 2025-10-24).
  Read: 2026-12-07. URL:
  `http://web.archive.org/web/20261203011140/https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/`

  ```text
  Version Release Date: October 24, 2025
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/blob/a7e2b4629593dce0ec19f600e00e9904353fda2d/README.md`

  ```text
  is a streaming speech recognition model that also performs end-of-utterance
  ```

### G4 — yes

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_cache_aware_streaming_infer.py#L167-L167`

  ```text
  allow_mps: bool = False  # allow to select MPS device (Apple Silicon M-series GPU)
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_cache_aware_streaming_infer.py#L269-L269`

  ```text
  for step_num, (chunk_audio, chunk_lengths) in enumerate(streaming_buffer_iter):
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/README.md#L312-L312`

  ```text
  with `speech_to_text_cache_aware_streaming_infer.py`.
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/README.md#L302-L302`

  ```text
  by default it stops emitting tokens after the first `<EOU>`.
  ```

### G5 — yes

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/README.md#L3-L3`

  ```text
  (e.g., [nvidia/parakeet_realtime_eou_120m-v1]
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/README.md#L247-L247`

  ```text
  ++init_from_nemo_model=$PRETRAINED_NEMO \
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/conf/asr_eou/fastconformer_transducer_bpe_streaming_large.yaml#L186-L186`

  ```text
  att_context_size: [70, 1] # -1 means unlimited context
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/README.md#L89-L90`

  ```text
  "sou_time": 0.2,  # start of utterance time, in seconds
      "eou_time": 1.5,  # end of utterance time, in seconds
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/blob/a7e2b4629593dce0ec19f600e00e9904353fda2d/README.md#L116`

  ```text
  asr_model = nemo_asr.models.ASRModel.from_pretrained(model_name="nvidia/parakeet_realtime_eou_120m-v1")
  ```

- Source: official documentation (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/README.md#L240-L240`

  ```text
  SCRIPT=${NEMO_PATH}/examples/asr/asr_eou/speech_to_text_rnnt_eou_train.py
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/conf/asr_eou/fastconformer_transducer_bpe_streaming_large.yaml#L1-L1`

  ```text
  # It contains the default values for training a cache-aware streaming FastConformer-Transducer ASR+EOU model, large size (~120M) with sub-word encoding.
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/blob/a7e2b4629593dce0ec19f600e00e9904353fda2d/README.md#L65`

  ```text
  **Network Architecture:** cache-aware streaming FastConformer [2] with 17 encoder layers (attention context = [70,1]) and RNNT decoder. <br>
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/README.md#L242-L242`

  ```text
  CONFIG_NAME=fastconformer_transducer_bpe_streaming_xlarge
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/README.md#L231-L231`

  ```text
  PRETRAINED_NEMO=/path/to/nemotron-speech-streaming-en-0.6b.nemo
  ```

### P1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/blob/a7e2b4629593dce0ec19f600e00e9904353fda2d/README.md`

  ```text
  cache-aware streaming FastConformer [2] with 17 encoder layers (attention context = [70,1])
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/README.md#L312-L312`

  ```text
  `transcribe()` runs batched cache-aware streaming over the audio
  ```

## Ranking attributes

Checked 2026-12-08 (T5). A2 uses the definition of the author's ruling of 2026-12-08 (ticket commit
b28e830).

| Attribute                                 | Value      | Note                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| ----------------------------------------- | ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A1 parameter-efficient fine-tuning        | yes        | The owner's NeMo code gives the Conformer encoder adapters (ASRAdapterModelMixin, ConformerEncoderAdapter, linear and attention adapters; `train_asr_adapter.py` freezes everything and trains only the adapters). The adapters sit inside every ConformerLayer, whose forward takes cache_last_channel and cache_last_time, so they run in the cache-aware path. An adapted .nemo is restored with its adapters by `restore_from`, which the cache-aware streaming script uses. NeMo ASR has no LoRA for these classes (LoRA exists only under speechlm2). Strongest case: NeMo ships a config that adds adapters to the frozen encoder of this very size (cache-aware streaming ASR+EOU, large ~120M, att_context [70,1]) and trains the EOU model with it; the config does not name this checkpoint, the tie is the size and the EOU recipe. Merging adapters into base weights is not documented in NeMo's adapter docs, examples or mixins (searched docs/source/core/adapters, examples/asr/asr_adapters, tutorials/asr/asr_adapters, adapter_mixins.py for 'merge'; only output-merge strategies found); the linear adapter is a residual block, so a merge is not a plain weight add.                              |
| A2 export to a Mac runtime without Python | unclear    | not verified: Evidence that NeMo-Speech.cpp (or any non-Python streaming runtime) converts and streams a EOU cache-aware checkpoint: docs/asr/models.md and docs/model-conversion.md list no such model and mention no test; sherpa-onnx scripts/nemo has no exporter for this model and takes published names only; NeMo's own ONNX export has a `cache_support` flag but no owner runtime that streams the ONNX was found. Looked in NeMo-Speech.cpp v0.3.1 docs and conversion/asr.py, and sherpa-onnx scripts/nemo at the pinned commit. A third-party CoreML path exists but the chain is not established: FluidInference/mobius commit 1582afa3e67eca73240cf06df8aad1c63aa8d46c models/stt/parakeet-realtime-eou-120m/coreml/conversion_scripts/convert-parakeet-eou.py L199-L203 takes `--nemo-path` (restore_from), but its outputs (`parakeet_eou_encoder_streaming.mlpackage` L558-L560, encoder input `mel` L533, `tokenizer.json` L793) do not match what FluidAudio loads (commit ff94e1411a9936b7a60d9608e571adcb404a2ad6, Sources/FluidAudio/ASR/Parakeet/Streaming/EOU/StreamingEouAsrManager.swift L341-L356, L664-L669: `streaming_encoder.mlmodelc`, inputs `audio_signal`, `pre_cache`, `vocab.json`). |
| A3 decoder type                           | transducer | Card names a cache-aware FastConformer with an RNNT decoder; EOU is emitted as a token, not a second head.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| A4 parameter count                        | 120M       | Card states 120M parameters.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| A5 punctuation and capitalization         | no         | Card states the model does not output punctuation or capitalization.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |

A2 under the definition first committed (export to the runtime the G4 verdict cites): yes. G4 is
NeMo's cache-aware streaming script, which accepts a local .nemo path (`model_path`, restored with
`restore_from`).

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
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/conf/asr_eou/fastconformer_transducer_bpe_streaming_adapter.yaml#L1-L2`

  ```text
  # It contains the default values for training a cache-aware streaming FastConformer-Transducer ASR+EOU model, large size (~120M) with sub-word encoding.
  # This config adds trainable adapters to the frozen conformer encoder, and fully finetune the rnnt decoder.
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/speech_to_text_rnnt_eou_train.py#L340-L341`

  ```text
      if cfg.model.get("adapter", None) is not None:
          asr_model = setup_adapters(cfg, asr_model)
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/models/asr_eou_models.py#L372-L372`

  ```text
  class EncDecRNNTBPEEOUModel(EncDecRNNTBPEModel, ASREOUModelMixin):
  ```

### A2 — unclear

- Source: official documentation (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/docs/asr/models.md#L79-L80`

  ```text
  Use the root [`convert_model.py`](../../convert_model.py) converter for a custom
  checkpoint or alternate quantization. Follow the [model conversion
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/conversion/asr.py#L260-L260`

  ```text
          * model_config has a `joint` block ⇒ RNNT.
  ```

### A3 — transducer

- Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/blob/a7e2b4629593dce0ec19f600e00e9904353fda2d/README.md#L65`

  ```text
  **Network Architecture:** cache-aware streaming FastConformer [2] with 17 encoder layers (attention context = [70,1]) and RNNT decoder. <br>
  ```

### A4 — 120M

- Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/blob/a7e2b4629593dce0ec19f600e00e9904353fda2d/README.md#L67`

  ```text
  **Number of model parameters:** 120M <br>
  ```

### A5 — no

- Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/blob/a7e2b4629593dce0ec19f600e00e9904353fda2d/README.md#L33`

  ```text
  The model supports only English and does not output punctuation or capitalization.
  ```

### A2 (first definition) — yes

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
