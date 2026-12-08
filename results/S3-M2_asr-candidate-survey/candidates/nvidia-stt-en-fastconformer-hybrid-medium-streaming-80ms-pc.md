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

## Ranking attributes

Checked 2026-12-08 (T5). A2 uses the definition of the author's ruling of 2026-12-08 (ticket commit
b28e830).

| Attribute                                 | Value            | Note                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| ----------------------------------------- | ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| A1 parameter-efficient fine-tuning        | yes              | The owner's NeMo code gives the Conformer encoder adapters (ASRAdapterModelMixin, ConformerEncoderAdapter, linear and attention adapters; `train_asr_adapter.py` freezes everything and trains only the adapters). The adapters sit inside every ConformerLayer, whose forward takes cache_last_channel and cache_last_time, so they run in the cache-aware path. An adapted .nemo is restored with its adapters by `restore_from`, which the cache-aware streaming script uses. NeMo ASR has no LoRA for these classes (LoRA exists only under speechlm2). Class: EncDecHybridRNNTCTCBPEModel (named by the card), which subclasses EncDecRNNTModel; the adapters sit in the shared encoder, so they apply to both heads. Merging adapters into base weights is not documented in NeMo's adapter docs, examples or mixins (searched docs/source/core/adapters, examples/asr/asr_adapters, tutorials/asr/asr_adapters, adapter_mixins.py for 'merge'; only output-merge strategies found); the linear adapter is a residual block, so a merge is not a plain weight add. |
| A2 export to a Mac runtime without Python | unclear          | not verified: Evidence that NeMo-Speech.cpp (or any non-Python streaming runtime) converts and streams a hybrid cache-aware checkpoint: docs/asr/models.md and docs/model-conversion.md list no such model and mention no test; sherpa-onnx scripts/nemo has no exporter for this model and takes published names only; NeMo's own ONNX export has a `cache_support` flag but no owner runtime that streams the ONNX was found. Looked in NeMo-Speech.cpp v0.3.1 docs and conversion/asr.py, and sherpa-onnx scripts/nemo at the pinned commit.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| A3 decoder type                           | hybrid-decodable | Hybrid RNNT/CTC (joint Transducer and CTC loss). NeMo's cache-aware streaming script selects the CTC head alone via decoder_type=ctc, and the card documents CTC decoding with the same checkpoint. The card does not name the streaming script, but the script's hybrid option applies to any hybrid model trained in streaming mode. The mixin's conformer_stream_step (mixins.py L714-L716) branches on EncDecHybridRNNTCTCModel with cur_decoder == "ctc", so the CTC head decodes streaming steps alone.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| A4 parameter count                        | 32M              | Card states about 32M parameters and a Params-32M badge.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| A5 punctuation and capitalization         | yes              | Card states the output has punctuation and capitalization.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |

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

- Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc/blob/915199e407dab61188ead46b7d8fd05596ea77f1/README.md#L150`

  ```text
  asr_model = nemo_asr.models.EncDecHybridRNNTCTCBPEModel.from_pretrained(model_name="nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc")
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/models/hybrid_rnnt_ctc_models.py#L40-L40`

  ```text
  class EncDecHybridRNNTCTCModel(EncDecRNNTModel, ASRBPEMixin, InterCTCMixin, ASRTranscriptionMixin):
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/models/hybrid_rnnt_ctc_bpe_models.py#L41-L41`

  ```text
  class EncDecHybridRNNTCTCBPEModel(EncDecHybridRNNTCTCModel, ASRBPEMixin):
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

- Source: source code (third-party). Read: 2026-12-08. URL:
  `https://github.com/k2-fsa/sherpa-onnx/blob/8ae312c41df3511fee4c730dc4a59e45a3a6b818/scripts/nemo/fast-conformer-hybrid-transducer-ctc/export-onnx-transducer.py#L49-L49`

  ```text
      asr_model = nemo_asr.models.ASRModel.from_pretrained(model_name=model_name)
  ```

- Source: source code (third-party). Read: 2026-12-08. URL:
  `https://github.com/k2-fsa/sherpa-onnx/blob/8ae312c41df3511fee4c730dc4a59e45a3a6b818/scripts/nemo/fast-conformer-hybrid-transducer-ctc/export-onnx-transducer.py#L89-L89`

  ```text
      asr_model.set_export_config({"decoder_type": "rnnt", "cache_support": True})
  ```

### A3 — hybrid-decodable

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_cache_aware_streaming_infer.py#L67-L69`

  ```text
  For Hybrid ASR models which have two decoders, you may select the decoder by decoder_type DECODER_TYPE, where DECODER_TYPE can be "ctc" or "rnnt".
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_cache_aware_streaming_infer.py#L365-L366`

  ```text
  if cfg.decoder_type is not None:
      decoding_cfg = cfg.rnnt_decoding if cfg.decoder_type == 'rnnt' else cfg.ctc_decoding
  ```

- Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc/blob/915199e407dab61188ead46b7d8fd05596ea77f1/README.md#L172`

  ```text
  Using CTC mode inference:
  ```

- Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc/blob/915199e407dab61188ead46b7d8fd05596ea77f1/README.md#L119`

  ```text
  The model is trained in a multitask setup with hybrid Transducer decoder (RNNT) and Connectionist Temporal Classification (CTC) loss.
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/parts/mixins/mixins.py#L714-L716`

  ```text
          if isinstance(self, asr_models.EncDecCTCModel) or (
              isinstance(self, asr_models.EncDecHybridRNNTCTCModel) and self.cur_decoder == "ctc"
          ):
  ```

### A4 — 32M

- Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc/blob/915199e407dab61188ead46b7d8fd05596ea77f1/README.md#L83`

  ```text
  | [![Model size](https://img.shields.io/badge/Params-32M-lightgrey#model-badge)](#model-architecture)
  ```

### A5 — yes

- Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc/blob/915199e407dab61188ead46b7d8fd05596ea77f1/README.md#L135`

  ```text
  Outputs text in English with punctuation and capitalization.
  ```

- Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc/blob/915199e407dab61188ead46b7d8fd05596ea77f1/README.md#L299`

  ```text
  This model is trained with punctuation and capitalization and evaluated without punctuation and capitalization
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
