# lmcu000-zipformer-streaming-zh-en-vi-v4

- Checkpoints: `lmcu000/zipformer-streaming-zh-en-vi-v4`
- Publisher: lmcu000 (Hugging Face user)
- Family: lmcu000 streaming Zipformer transducer (icefall-derived), 112.9M
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value   | Note                    |
| -------------------------- | ------- | ----------------------- |
| G1 publicly available      | yes     | see Notes               |
| G2 license                 | unclear | not verified: see Notes |
| G3 streaming               | yes     | see Notes               |
| G4 local streaming runtime | yes     | see Notes               |
| G5 fine-tuning path        | unclear | not verified: see Notes |
| P1 native streaming        | yes     | see Notes               |

Commercial and redistribution terms: No terms stated for v4; the card asks for research / non-
commercial use only. Redistribution is not addressed.

## Notes

- G1: Files are listed and downloadable without login (HF API gated false; resolve URL answers
  307). The card's "This repository is private" does not match that.
- G2: not verified: a license statement for the v4 weights. The v4 card has no license field and
  no LICENSE file; its only terms are the sentence asking to treat the weights as research /
  non-commercial use, and it also says "This repository is private" although the files download
  without login. The earlier v1 repo (lmcu000/zipformer-streaming-zh-en-vi-2e) states CC BY-NC-SA
  4.0, but that is a different model.
- G3: Streaming Zipformer transducer, exported with a 0.8 s chunk.
- G4: sherpa-onnx streaming transducer with the repo's own ONNX files (owner's card gives the
  `OnlineRecognizer.from_transducer` call). macOS arm64 support and chunked decode lines are
  third-party (k2-fsa/sherpa-onnx at commit eca2bc57). The v4 ONNX export was not tested by me;
  only the cited sources.
- G5: not verified: `stage_v4/train_v4.py`, which the card names, is not in the v4 repo (files:
  README.md, onnx/\*, pytorch/final.pt) and the "project repo" holding it is not named or linked;
  no GitHub account or other repo of lmcu000 was found. The owner's published v1 `code/train.py`
  fine-tunes the 2,4,3,2,4-layer v1 model, not the v4 (2,4,6,6,4) configuration. Toolkit, as far
  as the sources show: icefall (v1 code vendors icefall's pruned_transducer_stateless7_streaming;
  the v1 card is tagged icefall; the v4 card says v4 builds on v1's code).
- P1: Streaming transducer exported with a fixed streaming chunk; sherpa-onnx decodes each ready
  chunk once. The card says text appears about 0.8 s after speech.

## Evidence

### G1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lmcu000/zipformer-streaming-zh-en-vi-v4/blob/d621268540889aa4f00e579604af3c5c454c4e35/README.md`

  ```text
  | `onnx/encoder-v4.onnx`, `decoder-v4.onnx`, `joiner-v4.onnx` | sherpa-onnx streaming transducer, fp32 |
  ```

### G2 — unclear

- not verified: a license statement for the v4 weights. The v4 card has no license field and no
  LICENSE file; its only terms are the sentence asking to treat the weights as research /
  non-commercial use, and it also says "This repository is private" although the files download
  without login. The earlier v1 repo (lmcu000/zipformer-streaming-zh-en-vi-2e) states CC BY-NC-SA
  4.0, but that is a different model.

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lmcu000/zipformer-streaming-zh-en-vi-v4/blob/d621268540889aa4f00e579604af3c5c454c4e35/README.md`

  ```text
  treat the weights as research / non-commercial use. This repository is private.
  ```

- Source: model card (publisher, earlier version of the model). Read: 2026-12-07. URL:
  `https://huggingface.co/lmcu000/zipformer-streaming-zh-en-vi-2e/blob/ba6774b741d4c981238fb803a8fc86740b5ba085/README.md`

  ```text
  CC BY-NC-SA 4.0 (non-commercial, share-alike), because some of the training data is
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lmcu000/zipformer-streaming-zh-en-vi-v4/blob/d621268540889aa4f00e579604af3c5c454c4e35/README.md`

  ```text
  Streaming Zipformer transducer for Vietnamese, Chinese and English (with Vietnamese-English and Chinese-English code-switching),
  ```

### G4 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lmcu000/zipformer-streaming-zh-en-vi-v4/blob/d621268540889aa4f00e579604af3c5c454c4e35/README.md`

  ```text
  r = sherpa_onnx.OnlineRecognizer.from_transducer(
  tokens="onnx/tokens.txt", encoder="onnx/encoder-v4.onnx", decoder="onnx/decoder-v4.onnx",
  ```

- Source: source code (third-party). Read: 2026-12-07. URL:
  `https://github.com/k2-fsa/sherpa-onnx/blob/eca2bc57fc7dce9e8044b3a62d0a3c88da70da78/README.md#L115-L116`

  ```text
  - x86, ``x86_64``, 32-bit ARM, 64-bit ARM (arm64, aarch64), RISC-V (riscv64), **RK NPU**, **Ascend NPU**
  - Linux, macOS, Windows, openKylin
  ```

- Source: source code (third-party). Read: 2026-12-07. URL:
  `https://github.com/k2-fsa/sherpa-onnx/blob/eca2bc57fc7dce9e8044b3a62d0a3c88da70da78/python-api-examples/speech-recognition-from-microphone.py#L151-L151`

  ```text
  recognizer = sherpa_onnx.OnlineRecognizer.from_transducer(
  ```

- Source: source code (third-party). Read: 2026-12-07. URL:
  `https://github.com/k2-fsa/sherpa-onnx/blob/eca2bc57fc7dce9e8044b3a62d0a3c88da70da78/python-api-examples/speech-recognition-from-microphone.py#L196-L198`

  ```text
  stream.accept_waveform(sample_rate, samples)
  while recognizer.is_ready(stream):
  recognizer.decode_stream(stream)
  ```

### G5 — unclear

- not verified: `stage_v4/train_v4.py`, which the card names, is not in the v4 repo (files:
  README.md, onnx/\*, pytorch/final.pt) and the "project repo" holding it is not named or linked;
  no GitHub account or other repo of lmcu000 was found. The owner's published v1 `code/train.py`
  fine-tunes the 2,4,3,2,4-layer v1 model, not the v4 (2,4,6,6,4) configuration. Toolkit, as far
  as the sources show: icefall (v1 code vendors icefall's pruned_transducer_stateless7_streaming;
  the v1 card is tagged icefall; the v4 card says v4 builds on v1's code).

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lmcu000/zipformer-streaming-zh-en-vi-v4/blob/d621268540889aa4f00e579604af3c5c454c4e35/README.md`

  ```text
  load with `build_v4_model` of `stage_v4/train_v4.py` in the project repo, on top of v1's code
  ```

- Source: source code (publisher, v1 model repo). Read: 2026-12-07. URL:
  `https://huggingface.co/lmcu000/zipformer-streaming-zh-en-vi-2e/blob/ba6774b741d4c981238fb803a8fc86740b5ba085/code/train.py`

  ```text
  Model, loss and optimiser are icefall's pruned_transducer_stateless7_streaming (vendored in
  icefall_zipformer/, with a pure-PyTorch RNN-T loss instead of k2). Training starts from the
  ```

### P1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lmcu000/zipformer-streaming-zh-en-vi-v4/blob/d621268540889aa4f00e579604af3c5c454c4e35/README.md`

  ```text
  `onnx/` is exported with a **0.8 s streaming chunk** (40 frames after subsampling; same `final.pt`; the chunk is an export setting).
  ```
