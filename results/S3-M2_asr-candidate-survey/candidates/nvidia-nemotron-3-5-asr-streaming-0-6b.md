# nvidia-nemotron-3-5-asr-streaming-0-6b

- Checkpoints: `nvidia/nemotron-3.5-asr-streaming-0.6b`
- Publisher: NVIDIA
- Family: NVIDIA cache-aware FastConformer
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value | Note                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| -------------------------- | ----- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G1 publicly available      | yes   | Public repo, not gated; `hf download` in the card (.nemo, safetensors, Q8 GGUF).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| G2 license                 | yes   | OpenMDW License Agreement, version 1.1 (OpenMDW-1.1): permission to deal in the Model Materials without restriction under all copyright, patent, database and trade secret rights; distributing requires the agreement and notices; rights end if the licensee sues over patent or copyright infringement by the Model Materials (unless a counter-suit); no restriction on outputs; as-is. Fine-tuning and private use allowed                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| G3 streaming               | yes   | Card: multilingual streaming ASR, chunk sizes 80 to 1120 ms.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| G4 local streaming runtime | yes   | NVIDIA NeMo-Speech.cpp lists this checkpoint, has `--stream`, installs on macOS, builds with Metal on Apple Silicon.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| G5 fine-tuning path        | yes   | One rule for every NeMo record: G5 is yes when (1) the owner's card or docs point to NeMo for training or fine-tuning this model and (2) NeMo's `speech_to_text_finetune.py` supports the model's class and keeps the checkpoint's own encoder config, or an owner recipe trains this architecture in that streaming config. Here: (1) the card says to use NeMo to train or fine-tune (L384) and loads the model with `ASRModel` (L396); (2) The script's docstring says it fine-tunes a model "of any instance type" without changing its core architecture (L17-L18) and restores the checkpoint with `ASRModel.restore_from` (L93) or `ASRModel.from_pretrained` (L100), so the cache-aware att_context saved in the checkpoint is kept (NeMo commit c9b3e90). NVIDIA's fine-tuning tutorial notebook for this model family also runs `speech_to_text_finetune.py` with the cache-aware streaming prompt config and `+init_from_nemo_model`, then streams the result. The notebook calls the model `nemotron-asr-streaming-rnnt-prompt` and leaves the checkpoint path as a placeholder, so its tie to this checkpoint rests on the file name and commit message. The cited yaml (42 layers, att_context_size [70, 6]) is not this checkpoint's architecture (the card says 24 layers); the script restores the checkpoint, so its own architecture is kept. |
| P1 native streaming        | yes   | Cache-aware encoder reuses caches; each frame processed once.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |

Commercial and redistribution terms: no commercial restriction ("without restriction");
redistribution allowed if the agreement and the copyright and origin notices come with it; outputs
unrestricted.

## Evidence

### G1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b/blob/ea30d66debe3740a08b573244286791d423d6b3e/README.md`

  ```text
  hf download nvidia/nemotron-3.5-asr-streaming-0.6b \
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b/blob/ea30d66debe3740a08b573244286791d423d6b3e/README.md`

  ```text
  Governing Terms: Use of the model is governed by the [OpenMDW-1.1]
  ```

- Source: license text (OpenMDW-1.1, version in URL). Read: 2026-12-07. URL:
  `https://openmdw.ai/license/1-1/`

  ```text
  permission is hereby granted, free of charge, to deal in the Model Materials without restriction
  ```

- Source: license text (OpenMDW-1.1, version in URL). Read: 2026-12-07. URL:
  `https://openmdw.ai/license/1-1/`

  ```text
  you shall retain in your distribution (1) a copy of this agreement
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b/blob/ea30d66debe3740a08b573244286791d423d6b3e/README.md`

  ```text
  **Nemotron 3.5 ASR** is a multilingual, streaming Automatic Speech Recognition (ASR) model
  ```

### G4 — yes

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/docs/asr/models.md#L19-L19`

  ```text
  [nvidia/nemotron-3.5-asr-streaming-0.6b]
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/docs/asr/models.md#L40-L40`

  ```text
  recorded streaming with `--stream`, and live microphone transcription.
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/README.md#L62-L62`

  ```text
  On Linux or macOS, run:
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/docs/build.md#L68-L68`

  ```text
  - Metal builds require macOS on Apple Silicon and the Xcode Command Line Tools;
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/docs/install.md#L165-L166`

  ```text
  On Apple Silicon, automatic selection installs `macos-aarch64-metal`; pass
  `--backend cpu` to install the smaller `macos-aarch64-cpu` archive.
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/docs/cli.md#L63-L64`

  ```text
  default. Add `--stream` to feed a recorded WAV through the streaming recognizer
  in 160 ms input chunks. `--live` also uses the streaming recognizer.
  ```

### G5 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b/blob/ea30d66debe3740a08b573244286791d423d6b3e/README.md`

  ```text
  To train, fine-tune or perform inference with this model, install [NVIDIA NeMo]
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/conf/fastconformer/cache_aware_streaming/fastconformer_transducer_bpe_streaming_prompt.yaml#L1-L1`

  ```text
  # Cache-aware streaming FastConformer-Transducer (RNNT-only) ASR model with prompt support
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/conf/fastconformer/cache_aware_streaming/fastconformer_transducer_bpe_streaming_prompt.yaml#L262-L262`

  ```text
  att_context_style: chunked_limited
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_transducer/speech_to_text_rnnt_bpe_prompt.py#L39-L39`

  ```text
  python speech_to_text_rnnt_bpe_prompt.py \
  ```

- Source: tutorial notebook (publisher, NVIDIA Riva). Read: 2026-12-07. URL:
  `https://github.com/nvidia-riva/tutorials/blob/83ca0000ed1b9c906f7ab0a9060a6ef3456466b6/asr-finetune-nemotron-3.5-asr-streaming-prompt.ipynb#L303-L303`

  ```text
  --config-name=fastconformer_transducer_bpe_streaming_prompt.yaml
  ```

- Source: tutorial notebook (publisher, NVIDIA Riva). Read: 2026-12-07. URL:
  `https://github.com/nvidia-riva/tutorials/blob/83ca0000ed1b9c906f7ab0a9060a6ef3456466b6/asr-finetune-nemotron-3.5-asr-streaming-prompt.ipynb#L304-L304`

  ```text
  +init_from_nemo_model={HF_CKPT}
  ```

- Source: tutorial notebook (publisher, NVIDIA Riva). Read: 2026-12-07. URL:
  `https://github.com/nvidia-riva/tutorials/blob/83ca0000ed1b9c906f7ab0a9060a6ef3456466b6/asr-finetune-nemotron-3.5-asr-streaming-prompt.ipynb#L12-L12`

  ```text
  This tutorial walks you through how to fine-tune an NVIDIA Riva nemotron-asr-streaming-rnnt-prompt acoustic model with NVIDIA NeMo.
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/speech_to_text_finetune.py#L93-L93`

  ```text
  asr_model = ASRModel.restore_from(restore_path=nemo_model_path)
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/conf/fastconformer/cache_aware_streaming/fastconformer_transducer_bpe_streaming_prompt.yaml#L243-L243`

  ```text
  n_layers: 42
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b/blob/ea30d66debe3740a08b573244286791d423d6b3e/README.md#L301-L301`

  ```text
  - Encoder: Cache-Aware FastConformer with 24 layers
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b/blob/ea30d66debe3740a08b573244286791d423d6b3e/README.md#L396`

  ```text
  asr_model = nemo_asr.models.ASRModel.from_pretrained(model_name="nvidia/nemotron-3.5-asr-streaming-0.6b")
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/speech_to_text_finetune.py#L17-L18`

  ```text
  This script can used to fine-tune a speech-to-text model of any instance type when users want to
  fine-tune an existing model without changing its core architecture but may change the tokenizer.
  ```

### P1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b/blob/ea30d66debe3740a08b573244286791d423d6b3e/README.md`

  ```text
  This allows it to process only new audio chunks while reusing cached encoder context
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b/blob/ea30d66debe3740a08b573244286791d423d6b3e/README.md`

  ```text
  there are no overlapping computations; each processed frame is strictly non-overlapping.
  ```

## Ranking attributes

Checked 2026-12-08 (T5). A2 uses the definition of the author's ruling of 2026-12-08 (ticket commit
b28e830).

| Attribute                                 | Value      | Note                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| ----------------------------------------- | ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A1 parameter-efficient fine-tuning        | yes        | Not the same checkpoint as A2: PEFT (this value) and export (A2) do not hold together. NeMo adapters cannot be merged (not documented) and NeMo-Speech.cpp has no adapter code, so only a full fine-tune reaches the Mac runtime. The owner's NeMo code gives the Conformer encoder adapters (ASRAdapterModelMixin, ConformerEncoderAdapter, linear and attention adapters; `train_asr_adapter.py` freezes everything and trains only the adapters). The adapters sit inside every ConformerLayer, whose forward takes cache_last_channel and cache_last_time, so they run in the cache-aware path. An adapted .nemo is restored with its adapters by `restore_from`, which the cache-aware streaming script uses. NeMo ASR has no LoRA for these classes (LoRA exists only under speechlm2). Class: the prompt model EncDecRNNTBPEModelWithPrompt (tied to nemotron-3.5 by NeMo-Speech.cpp conversion/asr.py L233-L234) subclasses EncDecRNNTBPEModel; the card names no class. Deployment: NeMo-Speech.cpp (this record's G4 runtime) has no adapter code (absence check in v0.3.1 conversion/asr.py, docs/model-conversion.md, docs/asr/models.md and src/asr), so an adapter-tuned model would need merging or a full fine-tune to reach it. Merging adapters into base weights is not documented in NeMo's adapter docs, examples or mixins (searched docs/source/core/adapters, examples/asr/asr_adapters, tutorials/asr/asr_adapters, adapter_mixins.py for 'merge'; only output-merge strategies found); the linear adapter is a residual block, so a merge is not a plain weight add. |
| A2 export to a Mac runtime without Python | yes        | Not the same checkpoint as A1: PEFT (A1) and export (this value) do not hold together. NeMo adapters cannot be merged (not documented) and NeMo-Speech.cpp has no adapter code, so only a full fine-tune reaches the Mac runtime. NeMo-Speech.cpp v0.3.1 (NVIDIA): `convert_model.py` takes a local .nemo (so a full fine-tune of this checkpoint), writes a GGUF with cache_supported, and the runtime streams it (`--stream`, 160 ms chunks, live microphone) on Apple Silicon (Metal). Only a full fine-tune: the converter has no adapter handling, so adapters are neither merged nor run. The converter writes the prompt metadata of nemotron-3.5 (asr.py L517-L522), so the prompt model converts too. Export coverage: the documented export path is for a full fine-tune; none of the sources fetched export an adapter-tuned checkpoint (no adapter handling, no merge step).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| A3 decoder type                           | transducer | Card names a cache-aware FastConformer encoder with an RNN-T decoder and language-ID prompt conditioning.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| A4 parameter count                        | 600M       | Card badge and network-architecture list give 600M parameters.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| A5 punctuation and capitalization         | yes        | Card states the output has punctuation and capitalization (and an appended language tag when target_lang=auto).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |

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
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/conversion/asr.py#L233-L234`

  ```text
  # Language-ID prompt conditioning (EncDecRNNTBPEModelWithPrompt, e.g.
  # nemotron-3.5). num_prompts is the one-hot width; the dictionary maps a
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/nemo/collections/asr/models/rnnt_bpe_models_prompt.py#L67-L67`

  ```text
  class EncDecRNNTBPEModelWithPrompt(PromptStreamingMixin, EncDecRNNTBPEModel, ASRTranscriptionMixin):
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
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/docs/asr/models.md#L39-L40`

  ```text
  The CLI uses this model by default. It supports whole-file recognition,
  recorded streaming with `--stream`, and live microphone transcription.
  ```

- Source: official documentation (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/README.md#L35-L35`

  ```text
  Streaming speech recognition with Nemotron Speech Streaming 0.6B (Q8_0), 160 ms chunks:
  ```

- Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/conversion/asr.py#L517-L519`

  ```text
              # Language-ID prompt conditioning lives under model_defaults for
              # prompt-conditioned multilingual models (nemotron-3.5). Absent =>
              # plain RNNT (num_prompts stays 0, no prompt metadata emitted).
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
  `https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b/blob/ea30d66debe3740a08b573244286791d423d6b3e/README.md#L285`

  ```text
  **Architecture Type:** FastConformer-CacheAware-RNNT with Prompt
  ```

### A4 — 600M

- Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b/blob/ea30d66debe3740a08b573244286791d423d6b3e/README.md#L303`

  ```text
  - Parameters: 600M
  ```

### A5 — yes

- Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b/blob/ea30d66debe3740a08b573244286791d423d6b3e/README.md#L584`

  ```text
  **Other Properties Related to Output:** No Maximum Character Length, transcribe punctuation and capitalization.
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
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/docs/asr/models.md#L39-L40`

  ```text
  The CLI uses this model by default. It supports whole-file recognition,
  recorded streaming with `--stream`, and live microphone transcription.
  ```

- Source: official documentation (publisher). Read: 2026-12-08. URL:
  `https://github.com/NVIDIA/NeMo-Speech.cpp/blob/abb0523d8c9cd47737ebf0f6cbe389e5537ff0f8/README.md#L35-L35`

  ```text
  Streaming speech recognition with Nemotron Speech Streaming 0.6B (Q8_0), 160 ms chunks:
  ```
