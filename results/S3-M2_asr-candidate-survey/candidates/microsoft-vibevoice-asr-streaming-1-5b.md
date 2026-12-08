# microsoft-vibevoice-asr-streaming-1-5b

- Checkpoints: `microsoft/VibeVoice-ASR-Streaming-1.5B`
- Publisher: Microsoft
- Family: Microsoft VibeVoice-ASR-Streaming
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value   | Note                                                                                                                                                                                                                                                                                                                                                                                                                        |
| -------------------------- | ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G1 publicly available      | yes     | weights listed on the Hugging Face repo, not gated (HF API gated=false); the paper says the weights are released                                                                                                                                                                                                                                                                                                            |
| G2 license                 | yes     | MIT License (Copyright (c) 2025 Microsoft; the same license on the checkpoint card and the VibeVoice repo)                                                                                                                                                                                                                                                                                                                  |
| G3 streaming               | yes     | emits text once per audio chunk as the speaker talks (publisher docs)                                                                                                                                                                                                                                                                                                                                                       |
| G4 local streaming runtime | unclear | not verified: a publisher statement or run of the streaming code on Apple silicon (MPS or CPU); the file demo accepts mps and cpu, but the streaming server demo loads bfloat16 and defaults to cuda, and the docs name only an NVIDIA container. The entries below are context, not sufficient.                                                                                                                            |
| G5 fine-tuning path        | no      | the publisher's only fine-tuning code (finetuning-asr, LoRA) is written and documented for microsoft/VibeVoice-ASR, the offline model, and trains whole-recording JSON targets with no chunk-interleaved text; it does not train the chunked streaming configuration                                                                                                                                                        |
| P1 native streaming        | yes     | streaming_generate_step advances the LM KV cache one chunk at a time and each chunk's text is emitted once (the server appends it to the transcript and never re-decodes it); the audio encoder is fed chunk plus lookahead windows, so a fixed lookahead (chunk_samples is dropped, lookahead kept) is re-encoded in the next window at constant cost; under the author's P1 reading (2026-12-07) this is native streaming |

Commercial and redistribution terms: MIT permits commercial use, modification, distribution and
sublicensing provided the copyright and permission notice are kept. The repo README separately
does not recommend commercial or real-world use without further testing.

## Evidence

### G1 — yes

- Source: paper (publisher). URL: `https://arxiv.org/abs/2609.02812v2`. Read: 2026-12-07.

  ```text
  We release the 1.5B and 7B model weights together with inference code.
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/microsoft/VibeVoice-ASR-Streaming-1.5B/blob/4262d23d8a539a6530cf64fbd0b1751ef9a30853/README.md`

  ```text
  license: mit
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/microsoft/VibeVoice-ASR-Streaming-1.5B/blob/4262d23d8a539a6530cf64fbd0b1751ef9a30853/README.md`

  ```text
  This project is licensed under the MIT License.
  ```

- Source: license file (publisher). Read: 2026-12-07. URL:
  `https://github.com/microsoft/VibeVoice/blob/16fb2cb1217c9934a886e1948ffb06120caa2df5/LICENSE#L1`

  ```text
  MIT License
  ```

- Source: repository README (publisher). Read: 2026-12-07. URL:
  `https://github.com/microsoft/VibeVoice/blob/16fb2cb1217c9934a886e1948ffb06120caa2df5/README.md#L212`

  ```text
  This model is intended for research and development purposes only.
  ```

### G3 — yes

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/microsoft/VibeVoice/blob/16fb2cb1217c9934a886e1948ffb06120caa2df5/docs/vibevoice-asr-streaming.md#L3`

  ```text
  It emits text once per audio chunk, so a transcript appears as the speaker talks.
  ```

### G4 — unclear

- not verified: a publisher statement or run of the streaming code on Apple silicon (MPS or CPU):
  the streaming file demo lists mps and cpu as device choices, but the streaming server demo loads
  bfloat16 with --device defaulting to cuda (demo/vibevoice_asr_streaming_fastapi_demo.py L61, L361)
  and docs/vibevoice-asr-streaming.md names only an NVIDIA CUDA container; no macOS or MPS run is
  documented. Sources read:

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/microsoft/VibeVoice/blob/16fb2cb1217c9934a886e1948ffb06120caa2df5/demo/vibevoice_asr_streaming_inference_from_file.py#L80`

  ```text
          choices=["cuda", "cpu", "mps", "xpu"],
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/microsoft/VibeVoice/blob/16fb2cb1217c9934a886e1948ffb06120caa2df5/demo/vibevoice_asr_streaming_inference_from_file.py#L116-L117`

  ```text
      model_dtype = torch.bfloat16 if args.device == "cuda" else torch.float32
      model = VibeVoiceASRForConditionalGeneration.from_pretrained(
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/microsoft/VibeVoice/blob/16fb2cb1217c9934a886e1948ffb06120caa2df5/demo/vibevoice_asr_streaming_fastapi_demo.py#L82-L83`

  ```text
      features = model.encode_speech(audio.unsqueeze(0))
      text, _ = model.streaming_generate_step(
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/microsoft/VibeVoice/blob/16fb2cb1217c9934a886e1948ffb06120caa2df5/demo/vibevoice_asr_streaming_fastapi_demo.py#L61`

  ```text
          dtype=torch.bfloat16,
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/microsoft/VibeVoice/blob/16fb2cb1217c9934a886e1948ffb06120caa2df5/demo/vibevoice_asr_streaming_fastapi_demo.py#L361`

  ```text
      parser.add_argument("--device", default="cuda")
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/microsoft/VibeVoice/blob/16fb2cb1217c9934a886e1948ffb06120caa2df5/docs/vibevoice-asr-streaming.md#L9`

  ```text
  We recommend using NVIDIA Deep Learning Container to manage the CUDA environment.
  ```

### G5 — no

- Source: fine-tuning README (publisher). Read: 2026-12-07. URL:
  `https://github.com/microsoft/VibeVoice/blob/16fb2cb1217c9934a886e1948ffb06120caa2df5/finetuning-asr/README.md#L68-L69`

  ```text
  torchrun --nproc_per_node=1 lora_finetune.py \
      --model_path microsoft/VibeVoice-ASR \
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/microsoft/VibeVoice/blob/16fb2cb1217c9934a886e1948ffb06120caa2df5/finetuning-asr/lora_finetune.py#L244`

  ```text
          This matches the expected model output format used in training.
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/microsoft/VibeVoice/blob/16fb2cb1217c9934a886e1948ffb06120caa2df5/finetuning-asr/lora_finetune.py#L260-L261`

  ```text
          # Return as compact JSON string (no spaces after separators)
          return json.dumps(formatted_segments, ensure_ascii=False, separators=(',', ':'))
  ```

### P1 — yes

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/microsoft/VibeVoice/blob/16fb2cb1217c9934a886e1948ffb06120caa2df5/vibevoice/modular/modeling_vibevoice_asr.py#L639`

  ```text
          """Streaming model: advance one audio chunk against the running KV cache."""
  ```

- Source: paper (publisher). URL: `https://arxiv.org/abs/2609.02812v2`. Read: 2026-12-07.

  ```text
  It interleaves fixed-size audio chunks, a small amount of lookahead audio and previous text.
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/microsoft/VibeVoice/blob/16fb2cb1217c9934a886e1948ffb06120caa2df5/demo/vibevoice_asr_streaming_fastapi_demo.py#L151-L152`

  ```text
              texts.append(text)
              # Drop the advance, keep the lookahead: it is the next chunk's
  ```
