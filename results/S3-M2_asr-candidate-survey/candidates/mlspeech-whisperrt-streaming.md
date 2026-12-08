# mlspeech-whisperrt-streaming

- Checkpoints: `MLSpeech/WhisperRT-Streaming`
- Publisher: MLSpeech (Hugging Face; code repo owner tomer9080, first author of arXiv 2508.12301)
- Family: MLSpeech WhisperRT (CarelessWhisper) causal streaming Whisper
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value   | Note                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| -------------------------- | ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G1 publicly available      | yes     | weights are .pt files in the model repo (HF API: gated false); the card says a Hugging Face access token is needed to download                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| G2 license                 | unclear | not verified: a license that covers the .pt weights: the card and the code repo license only code ("All other original code in this repository"), and the weights repo has no LICENSE file or license tag. The entries below are context, not sufficient; the card says dual license (MIT for Whisper-derived code, CC BY-NC 4.0 for all other original code) and base Whisper is MIT, but no statement names the weights                                                                                                                                           |
| G3 streaming               | yes     | fine-tuned Whisper that does real-time transcription on audio chunks of 40 to 1000 ms                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| G4 local streaming runtime | unclear | not verified: no doc or source states it runs on macOS or Apple Silicon (README: CUDA 12.4 only); streaming_transcribe.py calls pin_memory() on each chunk and its CPU/MPS behavior is not shown                                                                                                                                                                                                                                                                                                                                                                    |
| G5 fine-tuning path        | yes     | owner's training_code/train.py with --lora --streaming_train trains the causal chunked configuration (LoRA); the card points to it; the card links the repo tomer9080/CarelessWhisper-streaming (clone URL, cited below) and that repo's loader downloads weights from the MLSpeech Hugging Face org (id MLSpeech/CarelessWhisper-Streaming, which answered HTTP 307 to MLSpeech/WhisperRT-Streaming on 2026-12-07), so the code repo and the checkpoint share an owner; tomer9080 also matches the paper's first author name, same-person not independently proven |
| P1 native streaming        | unclear | not verified: evidence that the streaming text is emitted once and not revised: the paper says the decoder revises past predictions, discards unstable tokens and resumes decoding from the first unstable position. The entry above is context, not sufficient                                                                                                                                                                                                                                                                                                     |

Commercial and redistribution terms: CC BY-NC 4.0 part: no commercial use; the MIT part (Whisper-
derived) allows commercial use and redistribution with the notice. Redistribution of the original CC
BY-NC code is allowed non-commercially with attribution.

## Evidence

### G1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/MLSpeech/WhisperRT-Streaming/blob/9097bbada8c1a5c0a062c6bd018d39109c67c117/README.md`

  ```text
  Make sure you are logged in with your token to access the models.
  ```

### G2 — unclear

- not verified: a license that covers the .pt weights: the card and the code repo license only code
  ("All other original code in this repository"), and the weights repo has no LICENSE file or
  license tag. The entries below are context, not sufficient. Sources read:

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/MLSpeech/WhisperRT-Streaming/blob/9097bbada8c1a5c0a062c6bd018d39109c67c117/README.md`

  ```text
  This repository uses a dual license:
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/MLSpeech/WhisperRT-Streaming/blob/9097bbada8c1a5c0a062c6bd018d39109c67c117/README.md`

  ```text
  are licensed under the **MIT License**.
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/MLSpeech/WhisperRT-Streaming/blob/9097bbada8c1a5c0a062c6bd018d39109c67c117/README.md`

  ```text
  Creative Commons Attribution-NonCommercial 4.0 International License (CC BY-NC 4.0)**.
  ```

- Source: repository README (owner repo linked from the card). Read: 2026-12-07. URL:
  `https://github.com/tomer9080/CarelessWhisper-streaming/blob/c09cb4bff4a2f47d87760b56c853331ea8114678/README.md#L239`

  ```text
  All other original code in this repository is licensed under the **Creative Commons Attribution-NonCommercial 4.0 International License (CC BY-NC 4.0)**.
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/MLSpeech/WhisperRT-Streaming/blob/9097bbada8c1a5c0a062c6bd018d39109c67c117/README.md`

  ```text
  which can handle causal data and perform real-time transcription.
  ```

### G4 — unclear

- not verified: no doc or source states it runs on macOS or Apple Silicon (README: CUDA 12.4 only);
  streaming_transcribe.py calls pin_memory() on each chunk and its CPU/MPS behavior is not shown.

### G5 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/MLSpeech/WhisperRT-Streaming/blob/9097bbada8c1a5c0a062c6bd018d39109c67c117/README.md`

  ```text
  In order to train using LoRA, you can use our existing code.
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/MLSpeech/WhisperRT-Streaming/blob/9097bbada8c1a5c0a062c6bd018d39109c67c117/README.md`

  ```text
  python training_code/train.py \
  --lora \
  --streaming_train \
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/MLSpeech/WhisperRT-Streaming/blob/9097bbada8c1a5c0a062c6bd018d39109c67c117/README.md`

  ```text
  git clone https://github.com/tomer9080/CarelessWhisper-streaming
  ```

- Source: source code (owner repo linked from the card). Read: 2026-12-07. URL:
  `https://github.com/tomer9080/CarelessWhisper-streaming/blob/c09cb4bff4a2f47d87760b56c853331ea8114678/whisper_rt/__init__.py#L295`

  ```text
  hf_hub_download(repo_id="MLSpeech/CarelessWhisper-Streaming"
  ```

### P1 — unclear

- not verified: evidence that the streaming text is emitted once and not revised: the paper says the
  decoder revises past predictions, discards unstable tokens and resumes decoding from the first
  unstable position. The earlier paper entry is context, not sufficient. Sources read:

- Source: paper (publisher). URL: `https://arxiv.org/abs/2508.12301v2`. Read: 2026-12-07.

  ```text
  The encoder is made causal to process audio incrementally, while the decoder conditions on partial encoder states
  ```

- Source: paper (publisher). URL: `https://arxiv.org/html/2508.12301v2`. Read: 2026-12-07.

  ```text
  we propose a decoding mechanism that supports token-level regression, allowing the decoder to revise past predictions in light of new information.
  ```

- Source: paper (publisher). URL: `https://arxiv.org/html/2508.12301v2`. Read: 2026-12-07.

  ```text
  In contrast, unstable tokens, those with inconsistent predictions are discarded, and decoding is resumed from the first unstable position.
  ```
