# banafo-kroko-asr-en-community-streaming-001

- Checkpoints: `Banafo/Kroko-ASR/Kroko-EN-Community-64-L-Streaming-001`,
  `Banafo/Kroko-ASR/Kroko-EN-Community-128-L-Streaming-001`
- Publisher: Banafo (Kroko)
- Family: Banafo Kroko streaming Zipformer transducer (community models)
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value   | Note                                                |
| -------------------------- | ------- | --------------------------------------------------- |
| G1 publicly available      | yes     | see Notes                                           |
| G2 license                 | yes     | CC BY-SA, version not named on the card (see Notes) |
| G3 streaming               | yes     | see Notes                                           |
| G4 local streaming runtime | yes     | see Notes                                           |
| G5 fine-tuning path        | unclear | not verified: see Notes                             |
| P1 native streaming        | yes     | see Notes                                           |

Commercial and redistribution terms: CC-BY-SA (per card prose) allows commercial use and
redistribution with attribution and share-alike; the card also sells separate commercial/OEM
models. Terms for the `.data` files rest on the card prose only (LICENSE file empty).

## Notes

- G1: Both `.data` files are in the public repo (not gated, resolve URL answers 302 to the CDN
  without login; repo revision d45212aeb212dd66083dd22710c9954f40ff8cc1).
- G2: The card's prose says the community models are CC-BY-SA (version not stated). G2 stays `yes`
  because every CC BY-SA version allows adaptation (fine-tuning) and private use. The version
  cannot be named: the card names none, the card metadata says `license: other` and `license_name: test`, and the repo's LICENSE file is empty (0 bytes at this revision). The card revision
  de5691bd6bc42533dd620fca38ee09edb96b8e29 says "the new ones (with .data extension ) are CC-BY-SA
  licensed" and docs.kroko.ai/on-premise says "Licensed under CC-BY-SA".
- G3: Model names carry "Streaming"; the card mentions WebSockets for streaming and kroko-onnx
  emits partial results.
- G4: kroko-onnx (the publisher's own runtime) builds natively on Apple Silicon (arm64) and loads
  the `.data` model through `OnlineRecognizer`; free community models need no license key. The
  microphone example
  feeds accept_waveform, is_ready and decode_stream in a loop. The macOS build documented is the
  Python wheel only. Not tested by me. The `.data` file loading is inside the runtime; the README
  gives `model_path`
  only.
- G5: not verified: a training or fine-tuning guide or code. The card says "Use our training
  guides" but links none; the docs site (docs.kroko.ai) lists Getting started, On-premise models,
  Hosted API, Integration demos and Languages, with no training page; the kroko-ai GitHub
  organization has five repositories (kroko-onnx, kroko-onnx-home-assistant, integration-demos,
  code-samples, .github), none a trainer. Fine-tuning is offered only as a paid service ("Work
  with us to create fine-tuned models").
- P1: Streaming transducer behind `OnlineRecognizer` with partial results; nothing in the sources
  says audio is decoded again. The model architecture of the `.data` files is stated only as
  "Zipformer models" on the card.

## Evidence

### G1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/Banafo/Kroko-ASR/blob/d45212aeb212dd66083dd22710c9954f40ff8cc1/README.md`

  ```text
  - 🤗 **[Hugging Face](https://huggingface.co/Banafo/Kroko-ASR)** – explore our models, try live demos, and contribute feedback.
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/Banafo/Kroko-ASR/blob/d45212aeb212dd66083dd22710c9954f40ff8cc1/README.md`

  ```text
  - Licensed under **CC-BY-SA**.
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/Banafo/Kroko-ASR/blob/d45212aeb212dd66083dd22710c9954f40ff8cc1/README.md`

  ```text
  license: other
  license_name: test
  license_link: LICENSE
  ```

- Source: model card (publisher), earlier revision. Read: 2026-12-07. URL:
  `https://huggingface.co/Banafo/Kroko-ASR/blob/de5691bd6bc42533dd620fca38ee09edb96b8e29/README.md#L22`

  ```text
  the new ones (with .data extension ) are CC-BY-SA licensed
  ```

- Source: official documentation (publisher), archived snapshot. Read: 2026-12-07. URL:
  `https://web.archive.org/web/20260415194332/https://docs.kroko.ai/on-premise/`

  ```text
  Licensed under CC-BY-SA
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/Banafo/Kroko-ASR/blob/d45212aeb212dd66083dd22710c9954f40ff8cc1/README.md`

  ```text
  - 📱 **Mobile & web ready** – works on Android, (iOS coming soon) in the browser via WASM, and with WebSockets for streaming.
  ```

- Source: documentation (publisher, kroko-onnx README). Read: 2026-12-07. URL:
  `https://github.com/kroko-ai/kroko-onnx/blob/f572b3b9494bef692142e05f3e1f0120845109b5/README.md#L304-L304`

  ```text
  - `partial` – the text of a not-yet-finished segment
  ```

### G4 — yes

- Source: documentation (publisher, kroko-onnx README). Read: 2026-12-07. URL:
  `https://github.com/kroko-ai/kroko-onnx/blob/f572b3b9494bef692142e05f3e1f0120845109b5/README.md#L111-L113`

  ```text
  ### macOS (Apple Silicon)

  Native arm64 wheel build — no Docker, no cross-compile. Tested on Apple Silicon
  ```

- Source: documentation (publisher, kroko-onnx README). Read: 2026-12-07. URL:
  `https://github.com/kroko-ai/kroko-onnx/blob/f572b3b9494bef692142e05f3e1f0120845109b5/README.md#L333-L334`

  ```text
  recognizer = kroko_onnx.OnlineRecognizer.from_transducer(
  model_path="path/to/model",
  ```

- Source: documentation (publisher, kroko-onnx README). Read: 2026-12-07. URL:
  `https://github.com/kroko-ai/kroko-onnx/blob/f572b3b9494bef692142e05f3e1f0120845109b5/README.md#L406-L408`

  ```text
  if not ready_list:
  break
  recognizer.decode_streams(ready_list)
  ```

- Source: documentation (publisher, kroko-onnx README). Read: 2026-12-07. URL:
  `https://github.com/kroko-ai/kroko-onnx/blob/f572b3b9494bef692142e05f3e1f0120845109b5/README.md#L358-L358`

  ```text
  | `key`                       | `str`    | `""`        | License key. Required only for **Pro models**. |
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/kroko-ai/kroko-onnx/blob/f572b3b9494bef692142e05f3e1f0120845109b5/python-api-examples/speech-recognition-from-microphone.py#L169-L171`

  ```text
              stream.accept_waveform(sample_rate, samples)
              while recognizer.is_ready(stream):
                  recognizer.decode_stream(stream)
  ```

### G5 — unclear

- not verified: a training or fine-tuning guide or code. The card says "Use our training guides"
  but links none; the docs site (docs.kroko.ai) lists Getting started, On-premise models, Hosted
  API, Integration demos and Languages, with no training page; the kroko-ai GitHub organization
  has five repositories (kroko-onnx, kroko-onnx-home-assistant, integration-demos, code-samples,
  .github), none a trainer. Fine-tuning is offered only as a paid service ("Work with us to create
  fine-tuned models").

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/Banafo/Kroko-ASR/blob/d45212aeb212dd66083dd22710c9954f40ff8cc1/README.md`

  ```text
  - **DIY:** Use our training guides to build and distribute your own models.
  ```

### P1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/Banafo/Kroko-ASR/blob/d45212aeb212dd66083dd22710c9954f40ff8cc1/README.md`

  ```text
  - ⚡ **Fast & lightweight** – optimized Zipformer models (Whisper and parakeet style coming).
  ```

- Source: documentation (publisher, kroko-onnx README). Read: 2026-12-07. URL:
  `https://github.com/kroko-ai/kroko-onnx/blob/f572b3b9494bef692142e05f3e1f0120845109b5/README.md#L304-L304`

  ```text
  - `partial` – the text of a not-yet-finished segment
  ```
