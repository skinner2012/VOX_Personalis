# moonshine-streaming-small

- Checkpoints: `UsefulSensors/moonshine-streaming-small`
- Publisher: moonshine-ai (Useful Sensors)
- Family: Moonshine AI Moonshine Streaming (Moonshine v2, ergodic streaming encoder)
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value | Note                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| -------------------------- | ----- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G1 publicly available      | yes   | Weights are public and not gated ('gated': false) with `model.safetensors` listed. The HF repo is published under the `moonshine-ai` organization; the organization was called `UsefulSensors` until recently and the publisher's docs say links under the old name no longer resolve, so pinned URLs use `moonshine-ai`; the model_id in the longlist keeps the old name `UsefulSensors/moonshine-streaming-small`.                                                                                                                                                                                                                                                                                                                                        |
| G2 license                 | yes   | MIT (card front matter `license: mit`; publisher LICENSE SECTION 1, MIT License, Copyright (c) 2025 Useful Sensors, Inc. (dba Moonshine AI)). The LICENSE says the models are MIT by default and this includes all streaming speech-to-text models; the non-commercial Moonshine Community License applies only to named legacy non-streaming non-English models, not to this checkpoint.                                                                                                                                                                                                                                                                                                                                                                   |
| G3 streaming               | yes   | The model is a streaming ASR model (sliding-window encoder); the Moonshine Voice `Transcriber` takes audio via `add_audio()` in chunks and emits text updates as audio is added.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| G4 local streaming runtime | yes   | Moonshine Voice framework (publisher, C++ core on ONNX Runtime; Swift package for macOS; Python wheel) streams the streaming checkpoints: `Transcriber` feeds 80 ms-aligned chunks through `process_audio_chunk` and `encode` with carried frontend/encoder state; `moonshine_voice.lora.export` converts this HF checkpoint into the five runtime graphs. HF Transformers is NOT counted (card: no efficient streaming yet). The Small/Tiny cards do not mention Voice; the link is the Voice catalog (Small Streaming 123M) and the export script that takes any Moonshine Streaming checkpoint.                                                                                                                                                          |
| G5 fine-tuning path        | yes   | Publisher code `moonshine_voice.lora` (`pip install 'moonshine-voice[finetune]'`) trains a LoRA (default rank 8 on decoder q/k/v) or full fine-tune (`--adapt full`) on a `MoonshineStreamingForConditionalGeneration` checkpoint, then exports it to the runtime graphs with the encoder sliding windows baked in. Documented runs use Streaming Medium; none uses Streaming Small, and the author ruled on 2026-12-07 that a documented run per size is not required: the owner's `moonshine_voice.lora` accepts any Moonshine streaming Hugging Face id (`--model`) and reads the dimensions from the checkpoint's config, whose `model_type: moonshine_streaming` is the class the script loads. Training needs a GPU per the docs; no Apple MPS claim. |
| P1 native streaming        | no    | The encoder is incremental, but on every update the runtime clears the decoder self-attention cache (`decoder_reset`) and decodes the text again from BOS over the accumulated encoder memory; speculative decoding only verifies the previous tokens. The streaming output therefore re-decodes the same audio. The paper (section 5) says the decoder is still full-attention autoregressive. Under the author's P1 reading (re-generating output already emitted counts as decoding the same audio again) this is not native.                                                                                                                                                                                                                            |

Commercial and redistribution terms: MIT permits use, copying, modification, merging, publishing,
distribution, sublicensing and selling, provided the copyright and permission notice are kept in
copies; no non-commercial or gating terms apply to this checkpoint.

Pinned repository for source URLs: `moonshine-ai/moonshine-streaming-small` at
`2c036506f23a09c18df5a50057599ba6d9280999`; GitHub `moonshine-ai/moonshine` at
`d8d8fa29d05ca67441a7719e70099f9f48917a93` (main, 2026-11-06).

## Evidence

### G1 — yes

- Source: model card API (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/api/models/moonshine-ai/moonshine-streaming-small/revision/2c036506f23a09c18df5a50057599ba6d9280999`

  ```text
  "gated":false,"disabled":false
  ```

- Source: model card API (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/api/models/moonshine-ai/moonshine-streaming-small/revision/2c036506f23a09c18df5a50057599ba6d9280999`

  ```text
  {"rfilename":"model.safetensors"}
  ```

- Source: official documentation. Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/docs/models/huggingface.md#L3-L3`

  ```text
  The organization was called `UsefulSensors` until recently,
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/docs/models/huggingface.md#L3-L3`

  ```text
  links under the old name no longer resolve.
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/moonshine-ai/moonshine-streaming-small/blob/2c036506f23a09c18df5a50057599ba6d9280999/README.md`

  ```text
  license: mit
  ```

- Source: source code (publisher license file). Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/LICENSE#L3-L5`

  ```text
  models are released under the MIT License by default, in every language and at
  every size. This includes all streaming speech-to-text models and all
  English-language models. See SECTION 1 for terms.
  ```

- Source: source code (publisher license file). Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/LICENSE#L35-L37`

  ```text
  Permission is hereby granted, free of charge, to any person obtaining a copy
  of this software and associated documentation files (the "Software"), to deal
  in the Software without restriction, including without limitation the rights
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/moonshine-ai/moonshine-streaming-small/blob/2c036506f23a09c18df5a50057599ba6d9280999/README.md`

  ```text
  pairs a lightweight 50~Hz audio frontend with a sliding-window Transformer
  encoder to deliver low-latency streaming ASR on edge-class hardware. The encoder
  ```

- Source: official documentation. Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/docs/using/transcription.md#L80-L82`

  ```text
      # Loop through the audio data in chunks to simulate live streaming
      # from a microphone or other source.
      chunk_duration = 0.1
  ```

- Source: official documentation. Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/docs/using/transcription.md#L96-L96`

  ```text
  As audio is added, the event listener you added will be called
  ```

### G4 — yes

- Source: official documentation. Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/README.md#L14-L14`

  ```text
  One library across [Python, JavaScript/WASM, iOS, Android, macOS, Linux, Windows,
  ```

- Source: official documentation. Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/docs/quickstart.md#L105-L105`

  ```text
  First [add `https://github.com/moonshine-ai/moonshine-swift/` as a package dependency
  ```

- Source: official documentation. Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/docs/moonshine-vs-whisper.md#L37-L37`

  ```text
  uses OnnxRuntime for good performance across systems
  ```

- Source: source code (publisher export script). Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/language-bindings/python/src/moonshine_voice/lora/export.py#L1-L1`

  ```text
  """Export a Hugging Face Moonshine Streaming checkpoint to the runtime's ONNX graphs.
  ```

- Source: source code (publisher export script). Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/language-bindings/python/src/moonshine_voice/lora/export.py#L15-L16`

  ```text
      python -m moonshine_voice.lora --export \
          --model moonshine-ai/moonshine-streaming-medium --output-dir float/
  ```

- Source: source code (publisher runtime). Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/core/transcriber.cpp#L1388-L1389`

  ```text
        int err = this->streaming_model->process_audio_chunk(
            &this->streaming_state, new_audio_data + offset, chunk_size, nullptr);
  ```

- Source: source code (publisher runtime). Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/core/transcriber.cpp#L1398-L1398`

  ```text
      int err = this->streaming_model->encode(&this->streaming_state, is_final,
  ```

- Source: source code (publisher runtime). Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/core/moonshine-c-api.h#L113-L113`

  ```text
  #define MOONSHINE_MODEL_ARCH_SMALL_STREAMING (4)
  ```

- Source: source code (publisher runtime). Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/core/transcriber.cpp#L35-L35`

  ```text
  model_arch == MOONSHINE_MODEL_ARCH_SMALL_STREAMING ||
  ```

- Source: source code (publisher runtime). Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/core/transcriber.cpp#L310-L310`

  ```text
  if (is_streaming_model_arch(model_arch)) {
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/docs/models/available-models.md#L17-L17`

  ```text
  | English    | Small Streaming  | 123 million  | 7.84%   | MIT     |
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/docs/using/benchmarks.md#L27-L27`

  ```text
  The MacBook Pro, Pixel 10a, and iPad (A16) Tiny / Small / Medium Streaming
  ```

### G5 — yes

- Source: source code (publisher training script). Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/language-bindings/python/src/moonshine_voice/lora/train.py#L1-L1`

  ```text
  """Train a LoRA adapter or full fine-tune on a Moonshine Streaming checkpoint.
  ```

- Source: source code (publisher training script). Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/language-bindings/python/src/moonshine_voice/lora/train.py#L316-L316`

  ```text
          model = MoonshineStreamingForConditionalGeneration.from_pretrained(
  ```

- Source: official documentation. Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/docs/models/domain-customization.md#L149-L149`

  ```text
  The default is a rank-8 LoRA on the decoder's self-attention q/k/v
  ```

- Source: official documentation. Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/docs/models/domain-customization.md#L206-L206`

  ```text
  `--adapt full` unfreezes the backbone (default LR `1e-5`)
  ```

- Source: source code (publisher export script). Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/language-bindings/python/src/moonshine_voice/lora/export.py#L379-L379`

  ```text
      windows = [tuple(w) for w in encoder_config.sliding_windows]
  ```

- Source: official documentation. Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/docs/models/domain-customization.md#L166-L166`

  ```text
  Needs a GPU.
  ```

- Source: source code (publisher training script). Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/language-bindings/python/src/moonshine_voice/lora/__main__.py#L93-L93`

  ```text
  help="HF hub id or local save_pretrained directory",
  ```

- Source: model config (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/moonshine-ai/moonshine-streaming-small/blob/2c036506f23a09c18df5a50057599ba6d9280999/config.json#L72-L72`

  ```text
  "model_type": "moonshine_streaming",
  ```

### P1 — no

- Source: source code (publisher runtime). Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/core/transcriber.cpp#L1416-L1416`

  ```text
    this->streaming_model->decoder_reset(&this->streaming_state);
  ```

- Source: source code (publisher runtime). Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/core/transcriber.cpp#L1428-L1429`

  ```text
    if (this->options.use_speculative_decoding && !is_new_segment &&
        !this->last_streaming_tokens.empty()) {
  ```

- Source: source code (publisher runtime). Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/core/moonshine-streaming-model.cpp#L1615-L1617`

  ```text
    state->k_self.clear();
    state->v_self.clear();
    state->cache_seq_len = 0;
  ```

- Source: official documentation. Read: 2026-12-07. URL:
  `https://github.com/moonshine-ai/moonshine/blob/d8d8fa29d05ca67441a7719e70099f9f48917a93/docs/models/domain-customization.md#L139-L139`

  ```text
  each revision is re-decoded
  ```

- Source: paper (publisher). URL: `https://arxiv.org/abs/2602.12241v1`. Read: 2026-12-07.

  ```text
  Moonshine v2 still employs a full-attention autoregressive decoder.
  ```
