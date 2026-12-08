# netease-youdao-confucius4-r2t2

- Checkpoints: `netease-youdao/Confucius4-R2T2`
- Publisher: NetEase Youdao
- Family: NetEase Youdao Confucius4-R2T2 (Qwen3-ASR decoder with stable-prefix streaming)
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value   | Note                                       |
| -------------------------- | ------- | ------------------------------------------ |
| G1 publicly available      | yes     | not gated; weights in repo                 |
| G2 license                 | yes     | NetEase Youdao Model Use License Agreement |
| G3 streaming               | yes     | stable-prefix streaming                    |
| G4 local streaming runtime | unclear | not verified: Linux CUDA only; no macOS    |
| G5 fine-tuning path        | unclear | not verified: no training code in repo     |
| P1 native streaming        | no      | no: re-feeds all audio each chunk          |

Commercial and redistribution terms: Commercial use is allowed unless the user or an affiliate has
over 100 million monthly active users or over RMB 1 billion annual revenue (then a separate
license is needed). Redistribution is allowed if recipients are bound by the agreement, notices
are kept, and derivatives carry the disclaimer; using the model or a derivative to improve another
AI model is limited to the model itself, its derivatives and non-commercial AI models.

## Notes

- G2: NetEase Youdao Model Use License Agreement (`MODEL_LICENSE`; the card says license `other`;
  the Chinese version prevails on conflict). Section 1.5(iii) counts re-training, fine-tuning,
  LoRA and parameter-efficient fine-tuning as Derivative Work, and section 2.1 licenses Use of the
  Model or any Derivative Work. Section 4.2 bars high-risk deployment (medical diagnosis and
  similar); section 5.1 allows revocation on breach. Code in the repo is Apache 2.0.
- P1: every streaming call appends the new chunk to the stored audio and passes all audio so far
  to the model again, with a rollback of the last tokens as prefix. That is re-decoding a growing
  buffer. The owner says cache reuse is future work for the GGUF routes. The committed text is
  stable, but the model call is not incremental.
- G3: streaming is a policy around a full-context Qwen3-ASR model (fine-tuned for stable
  prefixes), with chunks of 80 ms to 2 s.
- G4 not verified: a runtime for this checkpoint that runs on macOS or Apple Silicon: the owner
  ships prebuilt Linux x86_64 CUDA llama.cpp libraries, a vLLM path that needs CUDA, and no Metal,
  MPS or macOS build; a CPU-only rebuild is mentioned but no macOS streaming run.
- G5 not verified: owner training or fine-tuning code (SFT and GRPO): the GitHub repo at the
  pinned commit holds only inference, example, server and llama.cpp files.

## Evidence

### G1 — yes

- Source: model card metadata (publisher), HF API. Read: 2026-12-07. URL:
  `https://huggingface.co/api/models/netease-youdao/Confucius4-R2T2/revision/d07b4a593610c16074cfc941fba052a7a12eeda3`

  ```text
  "gated":false
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/netease-youdao/Confucius4-R2T2/blob/d07b4a593610c16074cfc941fba052a7a12eeda3/README.md`

  ```text
  The model weights are available on Hugging Face and ModelScope. Choose the
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/netease-youdao/Confucius4-R2T2/blob/d07b4a593610c16074cfc941fba052a7a12eeda3/README.md`

  ```text
  - **Model weights** are released under the [NetEase Model Use License Agreement]
  ```

- Source: license text (publisher). Read: 2026-12-07. URL:
  `https://github.com/netease-youdao/Confucius4-R2T2/blob/62757213befa282e7fbfe1bfde3c29577781527c/MODEL_LICENSE#L17-L17`

  ```text
  we grant you a worldwide, non-exclusive, non-transferable, royalty-free limited
  ```

- Source: license text (publisher). Read: 2026-12-07. URL:
  `https://github.com/netease-youdao/Confucius4-R2T2/blob/62757213befa282e7fbfe1bfde3c29577781527c/MODEL_LICENSE#L14-L14`

  ```text
  means downloading, copying, training, modifying, creating Derivative Works, distributing,
  ```

- Source: license text (publisher). Read: 2026-12-07. URL:
  `https://github.com/netease-youdao/Confucius4-R2T2/blob/62757213befa282e7fbfe1bfde3c29577781527c/MODEL_LICENSE#L18-L18`

  ```text
  had more than 100 million monthly active users in the immediately preceding calendar month
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/netease-youdao/Confucius4-R2T2/blob/d07b4a593610c16074cfc941fba052a7a12eeda3/README.md`

  ```text
  stable-prefix streaming automatic speech recognition (ASR) model.
  ```

### G4 — unclear

- not verified: a runtime for this checkpoint that runs on macOS or Apple Silicon: the owner ships
  prebuilt Linux x86_64 CUDA llama.cpp libraries, a vLLM path that needs CUDA, and no Metal, MPS
  or macOS build; a CPU-only rebuild is mentioned but no macOS streaming run. Sources read:

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/netease-youdao/Confucius4-R2T2/blob/62757213befa282e7fbfe1bfde3c29577781527c/r2t2_llama/README.md#L88-L88`

  ```text
  | platform | Linux x86_64, CUDA |
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/netease-youdao/Confucius4-R2T2/blob/62757213befa282e7fbfe1bfde3c29577781527c/pyproject.toml#L48-L48`

  ```text
  "Operating System :: POSIX :: Linux",
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/netease-youdao/Confucius4-R2T2/blob/d07b4a593610c16074cfc941fba052a7a12eeda3/README.md`

  ```text
  vLLM has strict CUDA / PyTorch compatibility requirements. If the install
  ```

### G5 — unclear

- not verified: owner training or fine-tuning code (SFT and GRPO): the GitHub repo at the pinned
  commit holds only inference, example, server and llama.cpp files. Sources read:

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/netease-youdao/Confucius4-R2T2/blob/d07b4a593610c16074cfc941fba052a7a12eeda3/README.md`

  ```text
  Two-stage training with SFT and GRPO updates only the language decoder;
  ```

### P1 — no

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/netease-youdao/Confucius4-R2T2/blob/62757213befa282e7fbfe1bfde3c29577781527c/r2t2/r2t2_asr.py#L322-L323`

  ```text
  - Each time a new chunk is ready, we append it to audio_accum and re-feed *all* audio seen
  so far to the model (no padding).
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/netease-youdao/Confucius4-R2T2/blob/62757213befa282e7fbfe1bfde3c29577781527c/r2t2/r2t2_asr.py#L418-L418`

  ```text
  inp = {"prompt": prompt, "multi_modal_data": {"audio": [state.audio_accum]}}
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/netease-youdao/Confucius4-R2T2/blob/62757213befa282e7fbfe1bfde3c29577781527c/r2t2_llama/README.md#L53-L54`

  ```text
  established for these GGUF routes; cache reuse and suffix verification
  remain future work.
  ```
