# apple-omni-router-speechcrawl-streaming-asr-0-6b-v1

- Checkpoints: `lelegu/omni-router-speechcrawl-streaming-asr-0.6b-v1`
- Publisher: Apple Machine Learning Research
- Family: Apple Omni-router Transformer (shared-router MoE, CTC)
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value   | Note                                                                                                                                                                                                                                                             |
| -------------------------- | ------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G1 publicly available      | yes     | not gated; Apple-linked repo                                                                                                                                                                                                                                     |
| G2 license                 | unclear | not verified: Apple Machine Learning Research Model License Agreement (no version number in the text); the license allows fine-tuning for Research Purposes, and whether the author's private dictation use counts as Research Purposes is left open by the text |
| G3 streaming               | yes     | card: conditioned on past and current speech                                                                                                                                                                                                                     |
| G4 local streaming runtime | unclear | not verified: only batched inference found                                                                                                                                                                                                                       |
| G5 fine-tuning path        | unclear | not verified: repo is inference code only                                                                                                                                                                                                                        |
| P1 native streaming        | unclear | not verified: no streaming procedure shown                                                                                                                                                                                                                       |

Commercial and redistribution terms: Not permitted: the Apple Machine Learning Research Model
License Agreement limits use and Model Derivatives to Research Purposes and excludes commercial
exploitation. Redistribution of the model or derivatives is allowed for Research Purposes if the
agreement is passed on, the attribution notice is given and derivatives are identified as such.

## Notes

- Publisher: the Hugging Face account is `lelegu`, an individual account. The card says
  `Developed by: Apple Machine Learning Research` and the Apple repo `apple/ml-omni-router-moe-asr`
  links
  this checkpoint, so the publisher is recorded as Apple. Owner code exists (that repo: inference
  only).
- G2: `apple-amlr`, the Apple Machine Learning Research Model License Agreement (`LICENSE_MODEL`,
  no version number in the text). It grants a personal, non-exclusive, non-transferable,
  revocable, limited license to use, copy, modify, distribute and create Model Derivatives
  (retraining and fine-tuning included) exclusively for Research Purposes, and Apple may terminate
  it for breach. Fine-tuning is allowed; private dictation use is not clearly inside Research
  Purposes, so the verdict is unclear.
- G3: the card says the model is streaming and the owner README lists it as streaming. The
  configuration sets a causal attention mask.
- The model is a CTC encoder; the owner's inference example runs whole files in batches.
- G2 not verified: whether the author's private dictation use counts as 'Research Purposes'
  (non-commercial scientific research with the sole intent to advance scientific knowledge); needs
  the author's ruling or Apple's answer.
- G4 not verified: a streaming inference loop for this checkpoint (state or KV cache carried
  across audio chunks) and any statement about macOS or Apple Silicon; the owner repo
  apple/ml-omni-router-moe-asr shows only batched whole-file inference.
- G5 not verified: owner training or fine-tuning code; the owner repo describes itself as
  inference code.
- P1 not verified: source showing how the causal model is fed piece by piece without re-decoding;
  the owner repo has no streaming inference code.

## Evidence

### G1 — yes

- Source: model card metadata (publisher), HF API. Read: 2026-12-07. URL:
  `https://huggingface.co/api/models/lelegu/omni-router-speechcrawl-streaming-asr-0.6b-v1/revision/0acbdf4eaffb22777902dc1df1c22dbbbab2fa83`

  ```text
  "gated":false
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/apple/ml-omni-router-moe-asr/blob/3b28e5eb16ee4f3b0053a37274ea5f8909ee39d0/README.md#L51-L51`

  ```text
  Model checkpoints can be downloaded from [Huggingface]
  ```

### G2 — unclear

- not verified: whether the author's private dictation use counts as 'Research Purposes'
  (non-commercial scientific research with the sole intent to advance scientific knowledge); needs
  the author's ruling or Apple's answer. Sources read:

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lelegu/omni-router-speechcrawl-streaming-asr-0.6b-v1/blob/0acbdf4eaffb22777902dc1df1c22dbbbab2fa83/README.md`

  ```text
  - **License:** apple-amlr
  ```

- Source: license text (publisher). Read: 2026-12-07. URL:
  `https://github.com/apple/ml-omni-router-moe-asr/blob/3b28e5eb16ee4f3b0053a37274ea5f8909ee39d0/LICENSE_MODEL#L22-L22`

  ```text
  exclusively for Research Purposes. You agree that any Model Derivatives You
  ```

- Source: license text (publisher). Read: 2026-12-07. URL:
  `https://github.com/apple/ml-omni-router-moe-asr/blob/3b28e5eb16ee4f3b0053a37274ea5f8909ee39d0/LICENSE_MODEL#L24-L26`

  ```text
  as well. "Research Purposes" means non-commercial scientific research and
  academic development activities, such as experimentation, analysis, testing
  conducted by You with the sole intent to advance scientific knowledge and
  ```

- Source: license text (publisher). Read: 2026-12-07. URL:
  `https://github.com/apple/ml-omni-router-moe-asr/blob/3b28e5eb16ee4f3b0053a37274ea5f8909ee39d0/LICENSE_MODEL#L27-L28`

  ```text
  research. "Research Purposes" does not include any commercial exploitation,
  product development or use in any commercial product or service.
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lelegu/omni-router-speechcrawl-streaming-asr-0.6b-v1/blob/0acbdf4eaffb22777902dc1df1c22dbbbab2fa83/README.md`

  ```text
  The model is streaming which transcribes speech conditioned only on past
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/apple/ml-omni-router-moe-asr/blob/3b28e5eb16ee4f3b0053a37274ea5f8909ee39d0/README.md#L62-L62`

  ```text
  | [omni-router-speechcrawl-streaming-asr-0.6b-v1]
  ```

### G4 — unclear

- not verified: a streaming inference loop for this checkpoint (state or KV cache carried across
  audio chunks) and any statement about macOS or Apple Silicon; the owner repo
  apple/ml-omni-router-moe-asr shows only batched whole-file inference. Sources read:

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/apple/ml-omni-router-moe-asr/blob/3b28e5eb16ee4f3b0053a37274ea5f8909ee39d0/README.md#L74-L74`

  ```text
  The model can be used for batched inference.
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/apple/ml-omni-router-moe-asr/blob/3b28e5eb16ee4f3b0053a37274ea5f8909ee39d0/pyproject.toml#L10-L10`

  ```text
  description = "Inference code for Omni-router ASR"
  ```

### G5 — unclear

- not verified: owner training or fine-tuning code; the owner repo describes itself as inference
  code. Sources read:

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/apple/ml-omni-router-moe-asr/blob/3b28e5eb16ee4f3b0053a37274ea5f8909ee39d0/pyproject.toml#L10-L10`

  ```text
  description = "Inference code for Omni-router ASR"
  ```

### P1 — unclear

- not verified: source showing how the causal model is fed piece by piece without re-decoding; the
  owner repo has no streaming inference code. Sources read:

- Source: model configuration (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lelegu/omni-router-speechcrawl-streaming-asr-0.6b-v1/blob/0acbdf4eaffb22777902dc1df1c22dbbbab2fa83/model_config.json`

  ```text
  "mask_type": "CAUSAL",
  ```
