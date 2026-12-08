# nvidia-multitalker-parakeet-streaming-0-6b-v1

- Checkpoints: `nvidia/multitalker-parakeet-streaming-0.6b-v1`
- Publisher: NVIDIA
- Family: NVIDIA cache-aware FastConformer
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value | Note                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| -------------------------- | ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| G1 publicly available      | yes   | Hugging Face API shows `gated: false` for revision `8749fc71fd6e2d88ef230159bbf2aea69b524ee1`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| G2 license                 | yes   | NVIDIA Open Model License Agreement (license: other, license_name nvidia-open-model-license; agreement text last modified October 24, 2025; the page URL is not versioned). Grants a perpetual, worldwide, royalty-free, revocable license to use and create derivative works; the licensee owns their Derivative Models.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| G3 streaming               | yes   | Streaming multitalker ASR with att_context_size [70,0] to [70,13] (80 ms to 1.12 s chunks); needs speaker diarization input and one model instance per speaker.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| G4 local streaming runtime | yes   | NVIDIA NeMo's multitalker streaming script (`speech_to_text_multitalker_streaming_infer.py`, commit c9b3e90624198e70c9962ff8e1f7d59dee4f47dc) is the owner's Method 2 in this model card, so the card ties it to this checkpoint; it feeds audio chunk by chunk through `perform_parallel_streaming_stt_spk` by default (`parallel_speaker_strategy: bool = True`; the serial `perform_serial_streaming_stt_spk` is the alternative; see P1). Plain PyTorch: the script picks CUDA, then MPS only when `allow_mps` is set (default False), else CPU, for the Sortformer diarizer; the ASR model is placed by the `device` field, default `'cuda'`, so on a Mac the user must pass `device=cpu` (or `mps`); the card's own commands do not show this override and no source shows a Mac run. NeMo's CI job `test-installs-macos` installs NeMo on `macos-latest`. The pipeline also needs the Streaming Sortformer diarizer and one ASR instance per speaker. NeMo-Speech.cpp does not support this model (no speaker-kernel support in its conversion).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| G5 fine-tuning path        | yes   | One rule for every NeMo record: G5 is yes when (1) the owner's card or docs point to NeMo for training or fine-tuning this model and (2) NeMo's `speech_to_text_finetune.py` supports the model's class and keeps the checkpoint's own encoder config, or an owner recipe trains this architecture in that streaming config. Here: (1) the card says to use NeMo to train or fine-tune and that the checkpoint can be fine-tuned (L259, L269); (2) the class `EncDecMultiTalkerRNNTBPEModel` subclasses `EncDecRNNTBPEModel` and defines its own `training_step` and dataloader (the owner's e2e test runs that training step on this checkpoint), and the script's docstring says it fine-tunes a model "of any instance type" without changing its core architecture (L17-L18) and restores the checkpoint with `ASRModel.restore_from` (L93) or `ASRModel.from_pretrained` (L100), so the cache-aware att_context saved in the checkpoint is kept (NeMo commit c9b3e90). Data caveat: the class's `_setup_dataloader_from_config` returns nothing unless `use_lhotse` is set (multitalker_asr_models.py L51-L52), so the default finetune yaml gives no dataloader and no owner source runs `speech_to_text_finetune.py` on this class; fine-tuning needs a lhotse data config with speaker targets, which a plain transcript manifest lacks, and no owner recipe for building them was found. The owner script `speech_to_text_mt_rnnt_bpe.py` builds the model from a user config (default config is offline), so it is context only. |
| P1 native streaming        | yes   | Cache-aware streaming: each chunk is processed once by the streaming loop (CacheAwareStreamingAudioBuffer plus the default perform_parallel_streaming_stt_spk, or the serial variant); both call `conformer_stream_step` with carried caches. No re-decode shown.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |

Commercial and redistribution terms: The license says models are commercially usable and Derivative
Models may be created and distributed; redistributing the Model requires giving recipients the
agreement and a notice text. Special terms (guardrails, litigation termination) apply.

## Evidence

### G1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/multitalker-parakeet-streaming-0.6b-v1/blob/8749fc71fd6e2d88ef230159bbf2aea69b524ee1/README.md#L269`

  ```text
  The model is available for use in the NeMo Framework[7], and can be used as a pre-trained checkpoint for inference or for fine-tuning on another dataset.
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/multitalker-parakeet-streaming-0.6b-v1/blob/8749fc71fd6e2d88ef230159bbf2aea69b524ee1/README.md#L2-L3`

  ```text
  license: other
  license_name: nvidia-open-model-license
  ```

- Source: license text (publisher). Read: 2026-12-07. URL:
  `http://web.archive.org/web/20261203011140/https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/`

  ```text
  Models are commercially usable.
  You are free to create and distribute Derivative Models.
  NVIDIA does not claim ownership to any outputs generated using the Models or Derivative Models.
  ```

- Source: license text (publisher). Read: 2026-12-07. URL:
  `http://web.archive.org/web/20261203011140/https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/`

  ```text
  NVIDIA hereby grants to You a perpetual, worldwide, non-exclusive, no-charge, royalty-free, revocable (as stated in Section 2.1) license to publicly perform, publicly display, reproduce, use, create derivative works of, make, have made, sell, offer for sale, distribute (through multiple tiers of distribution) and import the Model.
  ```

- Source: license text (publisher). Read: 2026-12-07. URL:
  `http://web.archive.org/web/20261203011140/https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/`

  ```text
  Last Modified: October 24, 2025
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/multitalker-parakeet-streaming-0.6b-v1/blob/8749fc71fd6e2d88ef230159bbf2aea69b524ee1/README.md#L215`

  ```text
  3. **Streaming Capable**: Designed for real-time streaming scenarios with configurable latency-accuracy tradeoffs
  ```

### G4 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/multitalker-parakeet-streaming-0.6b-v1/blob/8749fc71fd6e2d88ef230159bbf2aea69b524ee1/README.md#L335-L335`

  ```text
  Use [the multitalker streaming ASR example script file](https://github.com/NVIDIA-NeMo/NeMo/blob/main/examples/asr/asr_cache_aware_streaming/speech_to_text_multitalker_streaming_infer.py) in [NVIDIA NeMo Framework](https://github.com/NVIDIA-NeMo/NeMo) to launch. With this method, download the `.nemo` model files and specify that in the script:
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_multitalker_streaming_infer.py#L294-L299`

  ```text
  elif cfg.allow_mps and hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
              accelerator = 'mps'
              map_location = torch.device('mps')
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_multitalker_streaming_infer.py#L83-L83`

  ```text
  device: str = 'cuda'
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_multitalker_streaming_infer.py#L342-L342`

  ```text
  asr_model = asr_model.to(cfg.device)
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_multitalker_streaming_infer.py#L54-L54`

  ```text
      parallel_speaker_strategy: bool = True  # whether to use parallel speaker strategy
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_multitalker_streaming_infer.py#L250-L252`

  ```text
                      multispk_asr_streamer.perform_parallel_streaming_stt_spk(
                          step_num=step_num,
                          chunk_audio=chunk_audio,
  ```

- Source: source code (publisher, NeMo CI). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/.github/workflows/install-test.yml#L22-L22`

  ```text
  os: [macos-latest]
  ```

### G5 — yes

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_transducer/speech_to_text_mt_rnnt_bpe.py#L72-L72`

  ```text
  @hydra_runner(config_path="../conf/fastconformer", config_name="fast-conformer_transducer_bpe")
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_transducer/speech_to_text_mt_rnnt_bpe.py#L78-L78`

  ```text
  asr_model = EncDecMultiTalkerRNNTBPEModel(cfg=cfg.model, trainer=trainer)
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_transducer/speech_to_text_mt_rnnt_bpe.py#L81-L81`

  ```text
  asr_model.maybe_init_from_pretrained_checkpoint(cfg)
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/multitalker-parakeet-streaming-0.6b-v1/blob/8749fc71fd6e2d88ef230159bbf2aea69b524ee1/README.md#L259`

  ```text
  To train, fine-tune or perform multitalker ASR with this model, you will need to install [NVIDIA NeMo]
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/multitalker-parakeet-streaming-0.6b-v1/blob/8749fc71fd6e2d88ef230159bbf2aea69b524ee1/README.md#L269`

  ```text
  can be used as a pre-trained checkpoint for inference or for fine-tuning on another dataset.
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/multitalker-parakeet-streaming-0.6b-v1/blob/8749fc71fd6e2d88ef230159bbf2aea69b524ee1/README.md#L283`

  ```text
  asr_model = ASRModel.from_pretrained("nvidia/multitalker-parakeet-streaming-0.6b-v1")
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/models/multitalker_asr_models.py#L31-L31`

  ```text
  class EncDecMultiTalkerRNNTBPEModel(EncDecRNNTBPEModel, SpeakerKernelMixin):
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/models/multitalker_asr_models.py#L68-L69`

  ```text
  def training_step(self, batch, batch_nb):
      """Training step with speaker targets."""
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/models/rnnt_models.py#L605-L605`

  ```text
  self._train_dl = self._setup_dataloader_from_config(config=train_data_config)
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/speech_to_text_finetune.py#L189-L189`

  ```text
  asr_model.setup_training_data(cfg.model.train_ds)
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/tests/e2e_nightly/test_model_support_nvidia__multitalker_parakeet_streaming_0_6b_v1.py#L53-L53`

  ```text
  def test_model_training_step():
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

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/models/multitalker_asr_models.py#L51-L52`

  ```text
      def _setup_dataloader_from_config(self, config: Optional[Dict]):
          if config.get("use_lhotse"):
  ```

### P1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/multitalker-parakeet-streaming-0.6b-v1/blob/8749fc71fd6e2d88ef230159bbf2aea69b524ee1/README.md#L299`

  ```text
  streaming_buffer = CacheAwareStreamingAudioBuffer(
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_multitalker_streaming_infer.py#L202-L204`

  ```text
  multispk_asr_streamer.perform_serial_streaming_stt_spk(
  step_num=step_num,
  chunk_audio=chunk_audio,
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_multitalker_streaming_infer.py#L54-L54`

  ```text
      parallel_speaker_strategy: bool = True  # whether to use parallel speaker strategy
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_multitalker_streaming_infer.py#L250-L252`

  ```text
                      multispk_asr_streamer.perform_parallel_streaming_stt_spk(
                          step_num=step_num,
                          chunk_audio=chunk_audio,
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/parts/utils/multispk_transcribe_utils.py#L1566-L1568`

  ```text
          ) = self.asr_model.conformer_stream_step(
              processed_signal=active_chunk_audio,
              processed_signal_length=active_chunk_lengths,
  ```

## Ranking attributes

Checked 2026-12-08 (T5). A2 uses the definition of the author's ruling of 2026-12-08 (ticket commit
b28e830).

| Attribute                                 | Value      | Note                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| ----------------------------------------- | ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A1 parameter-efficient fine-tuning        | yes        | The owner's NeMo code gives the Conformer encoder adapters (ASRAdapterModelMixin, ConformerEncoderAdapter, linear and attention adapters; `train_asr_adapter.py` freezes everything and trains only the adapters). The adapters sit inside every ConformerLayer, whose forward takes cache_last_channel and cache_last_time, so they run in the cache-aware path. An adapted .nemo is restored with its adapters by `restore_from`, which the cache-aware streaming script uses. NeMo ASR has no LoRA for these classes (LoRA exists only under speechlm2). Class: EncDecMultiTalkerRNNTBPEModel subclasses EncDecRNNTBPEModel. The yes is inferred from inheritance: its speaker kernels are forward hooks that wrap the Conformer layers, and the adapters sit inside those layers, so the hooks should leave them alone; but the owner shows no adapter run for this class. Merging adapters into base weights is not documented in NeMo's adapter docs, examples or mixins (searched docs/source/core/adapters, examples/asr/asr_adapters, tutorials/asr/asr_adapters, adapter_mixins.py for 'merge'; only output-merge strategies found); the linear adapter is a residual block, so a merge is not a plain weight add. |
| A2 export to a Mac runtime without Python | unclear    | not verified: Evidence either way that this model converts and streams without Python: no NeMo-Speech.cpp doc or code names it or the speaker-kernel hooks (the quote in the evidence lists what is handled but does not say this model is unsupported); no ONNX, CoreML or MLX source found. Looked in NeMo-Speech.cpp v0.3.1 conversion/asr.py, docs/asr/models.md, docs/model-conversion.md and src/asr, and for sherpa-onnx or CoreML/MLX exporters of this model.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| A3 decoder type                           | transducer | Tagged RNNT; NeMo's training script for this model class builds EncDecMultiTalkerRNNTBPEModel (RNN-T); based on Nemotron-Speech-Streaming (RNNT). The card badge 'FastConformer-Transformer' does not name a decoder.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| A4 parameter count                        | 600M       | Card badge gives 600M parameters.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| A5 punctuation and capitalization         | unclear    | not verified: Publisher statement on punctuation/capitalization for this checkpoint; searched the card at the pinned revision (grep for punct/lower/capital/case found nothing) and the NeMo multitalker infer script and its docs.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |

A2 under the definition first committed (export to the runtime the G4 verdict cites): yes. G4 is
NeMo's multitalker streaming script, which accepts a local .nemo path
(`cfg.asr_model.endswith('.nemo')` then `ASRModel.restore_from`).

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
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/models/multitalker_asr_models.py#L31-L31`

  ```text
  class EncDecMultiTalkerRNNTBPEModel(EncDecRNNTBPEModel, SpeakerKernelMixin):
  ```

### A2 — unclear

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/conversion/asr.py#L6-L8`

  ```text
  Handles both architectures:
      * FastConformer-CTC (e.g. nvidia/parakeet-ctc-1.1b)
      * FastConformer-RNNT cache-aware (e.g. nvidia/nemotron-speech-streaming-en-0.6b)
  ```

### A3 — transducer

- Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/multitalker-parakeet-streaming-0.6b-v1/blob/8749fc71fd6e2d88ef230159bbf2aea69b524ee1/README.md#L38`

  ```text
  - RNNT
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_transducer/speech_to_text_mt_rnnt_bpe.py#L66`

  ```text
  from nemo.collections.asr.models import EncDecMultiTalkerRNNTBPEModel
  ```

- Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/multitalker-parakeet-streaming-0.6b-v1/blob/8749fc71fd6e2d88ef230159bbf2aea69b524ee1/README.md#L199`

  ```text
  This model is a streaming multitalker ASR model based on the [Nemotron-Speech-Streaming](https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b) model.
  ```

### A4 — 600M

- Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/multitalker-parakeet-streaming-0.6b-v1/blob/8749fc71fd6e2d88ef230159bbf2aea69b524ee1/README.md#L196`

  ```text
  | [![Model size](https://img.shields.io/badge/Params-600M-lightgrey#model-badge)](#model-architecture)
  ```

### A5 — unclear

- not verified: Publisher statement on punctuation/capitalization for this checkpoint; searched the
  card at the pinned revision (grep for punct/lower/capital/case found nothing) and the NeMo
  multitalker infer script and its docs.

### A2 (first definition) — yes

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_multitalker_streaming_infer.py#L324-L326`

  ```text
      if cfg.asr_model.endswith('.nemo'):
          logging.info(f"Using local ASR model from {cfg.asr_model}")
          asr_model = nemo_asr.models.ASRModel.restore_from(restore_path=cfg.asr_model)
  ```
