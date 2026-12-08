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
