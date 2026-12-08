# dengcunqin-paraformer-large-zh-cantonese-en-online

- Checkpoints: `dengcunqin/speech_paraformer-large_asr_nat-zh-cantonese-en-16k-vocab8501-online`
- Publisher: dengcunqin (ModelScope user)
- Family: dengcunqin FunASR streaming Paraformer-large (vocab 8501)
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value   | Note                                                   |
| -------------------------- | ------- | ------------------------------------------------------ |
| G1 publicly available      | yes     | see Notes                                              |
| G2 license                 | yes     | Card metadata `license: Apache License 2.0`; see Notes |
| G3 streaming               | yes     | see Notes                                              |
| G4 local streaming runtime | yes     | see Notes                                              |
| G5 fine-tuning path        | unclear | not verified: see Notes                                |
| P1 native streaming        | yes     | see Notes                                              |

Commercial and redistribution terms: Apache License 2.0 allows commercial use and redistribution
with notice and license text. The base model's own license (iic) was not checked.

## Notes

- G1: Weights `model.pt` (881 MB) are listed in the public ModelScope repo and downloadable by the
  FunASR `AutoModel` call. Revision read: branch `master`, commit
  e4a00371f24b40f5cd477643edffa7ee55f9f532 (ModelScope revisions API; tags v1.0.0 and v2.0.0 point
  to f9aefaecac514ce16a66802a5346053a022801f6). The pinned URL is the ModelScope API URL I
  fetched; the website has no per-revision URL I fetched.
- G2: Card metadata `license: Apache License 2.0`. The card also says this version is no longer
  updated.
- Languages: English is supported: the card lists 1w (10k) hours of English training audio.
- G3: The card gives a streaming API example with chunk_size [0, 10, 5] (600 ms) and an `is_final`
  flag.
- G4: FunASR `AutoModel` in PyTorch, fed chunk by chunk with a `cache` dict (card example). The
  card says it runs on Mac, without naming Apple Silicon; plain PyTorch CPU on macOS counts when the
  streaming code is plain PyTorch. Third-party FunASR (pinned 3b331ccd): its installation doc names
  Apple Silicon (arm64 interpreter), `config.yaml` names the class ParaformerStreaming, and
  `generate_chunk` encodes each chunk with the carried cache.
- G5: not verified: training or fine-tuning code published by dengcunqin for this streaming
  configuration. The card says only that fine-tuning is supported ("微调：加载训练好的模型…",
  `finetune-support: True`) and links FunASR, with no script or command for this vocab-8501 online
  model; the repo files are the weights, config.yaml, tokens and `write_tokens_from_txt.py` only.
  FunASR (Alibaba, not the owner) has an
  `examples/industrial_data_pretraining/paraformer_streaming/finetune.sh`, which I saw exist but
  did not verify applies to this checkpoint.
- P1: Streaming Paraformer with encoder and decoder chunk look-back and a per-stream cache; each
  chunk is passed once. The card does not discuss re-decoding.

## Evidence

### G1 — yes

- Source: model card (publisher, ModelScope). Read: 2026-12-07. URL:
  `https://modelscope.cn/api/v1/models/dengcunqin/speech_paraformer-large_asr_nat-zh-cantonese-en-16k-vocab8501-online/repo?Revision=e4a00371f24b40f5cd477643edffa7ee55f9f532&FilePath=README.md`

  ```text
  model = AutoModel(model="dengcunqin/speech_paraformer-large_asr_nat-zh-cantonese-en-16k-vocab8501-online", model_revision="master")
  ```

### G2 — yes

- Source: model card (publisher, ModelScope). Read: 2026-12-07. URL:
  `https://modelscope.cn/api/v1/models/dengcunqin/speech_paraformer-large_asr_nat-zh-cantonese-en-16k-vocab8501-online/repo?Revision=e4a00371f24b40f5cd477643edffa7ee55f9f532&FilePath=README.md`

  ```text
  license: Apache License 2.0
  ```

### G3 — yes

- Source: model card (publisher, ModelScope). Read: 2026-12-07. URL:
  `https://modelscope.cn/api/v1/models/dengcunqin/speech_paraformer-large_asr_nat-zh-cantonese-en-16k-vocab8501-online/repo?Revision=e4a00371f24b40f5cd477643edffa7ee55f9f532&FilePath=README.md`

  ```text
  - 流式语音识别api调用方式可参考如下范例：
  ```

### G4 — yes

- Source: model card (publisher, ModelScope). Read: 2026-12-07. URL:
  `https://modelscope.cn/api/v1/models/dengcunqin/speech_paraformer-large_asr_nat-zh-cantonese-en-16k-vocab8501-online/repo?Revision=e4a00371f24b40f5cd477643edffa7ee55f9f532&FilePath=README.md`

  ```text
  - 支持Linux-x86_64、Mac和Windows运行。
  ```

- Source: model card (publisher, ModelScope). Read: 2026-12-07. URL:
  `https://modelscope.cn/api/v1/models/dengcunqin/speech_paraformer-large_asr_nat-zh-cantonese-en-16k-vocab8501-online/repo?Revision=e4a00371f24b40f5cd477643edffa7ee55f9f532&FilePath=README.md`

  ```text
  res = model.generate(input=speech_chunk,
  cache=cache,
  is_final=is_final,
  ```

- Source: official documentation (third-party). Read: 2026-12-07. URL:
  `https://github.com/modelscope/FunASR/blob/3b331ccd09175e98c1a463d91447145f24a58114/docs/installation/installation.md#L31`

  ```text
  On Apple Silicon, use an arm64 interpreter and matching wheels throughout; do not mix an x86_64 Conda environment with arm64 packages.
  ```

- Source: model configuration (publisher, ModelScope). Read: 2026-12-07. URL:
  `https://modelscope.cn/api/v1/models/dengcunqin/speech_paraformer-large_asr_nat-zh-cantonese-en-16k-vocab8501-online/repo?Revision=e4a00371f24b40f5cd477643edffa7ee55f9f532&FilePath=config.yaml`

  ```text
  model: ParaformerStreaming
  ```

- Source: source code (third-party). Read: 2026-12-07. URL:
  `https://github.com/modelscope/FunASR/blob/3b331ccd09175e98c1a463d91447145f24a58114/funasr/models/paraformer_streaming/model.py#L42-L43`

  ```text
  @tables.register("model_classes", "ParaformerStreaming")
  class ParaformerStreaming(Paraformer):
  ```

- Source: source code (third-party). Read: 2026-12-07. URL:
  `https://github.com/modelscope/FunASR/blob/3b331ccd09175e98c1a463d91447145f24a58114/funasr/models/paraformer_streaming/model.py#L576-L578`

  ```text
          encoder_out, encoder_out_lens = self.encode_chunk(
              speech, speech_lengths, cache=cache, is_final=kwargs.get("is_final", False)
          )
  ```

### G5 — unclear

- not verified: training or fine-tuning code published by dengcunqin for this streaming
  configuration. The card says only that fine-tuning is supported ("微调：加载训练好的模型…",
  `finetune-support: True`) and links FunASR, with no script or command for this vocab-8501 online
  model; the repo files are the weights, config.yaml, tokens and `write_tokens_from_txt.py` only.
  FunASR (Alibaba, not the owner) has an
  `examples/industrial_data_pretraining/paraformer_streaming/finetune.sh`, which I saw exist but
  did not verify applies to this checkpoint.

- Source: model card (publisher, ModelScope). Read: 2026-12-07. URL:
  `https://modelscope.cn/api/v1/models/dengcunqin/speech_paraformer-large_asr_nat-zh-cantonese-en-16k-vocab8501-online/repo?Revision=e4a00371f24b40f5cd477643edffa7ee55f9f532&FilePath=README.md`

  ```text
  - 微调：加载训练好的模型，采用私有或者开源数据进行模型训练。
  ```

- Source: model card (publisher, ModelScope). Read: 2026-12-07. URL:
  `https://modelscope.cn/api/v1/models/dengcunqin/speech_paraformer-large_asr_nat-zh-cantonese-en-16k-vocab8501-online/repo?Revision=e4a00371f24b40f5cd477643edffa7ee55f9f532&FilePath=README.md`

  ```text
  基于Paraformer online large(iic/speech_paraformer-large_asr_nat-zh-cn-16k-common-vocab8404-online)，更换vocab，增加粤语部分字，通过在普通话1w小时、粤语100小时、英语1w小时音频数据集上进行训练1轮。
  ```

### P1 — yes

- Source: model card (publisher, ModelScope). Read: 2026-12-07. URL:
  `https://modelscope.cn/api/v1/models/dengcunqin/speech_paraformer-large_asr_nat-zh-cantonese-en-16k-vocab8501-online/repo?Revision=e4a00371f24b40f5cd477643edffa7ee55f9f532&FilePath=README.md`

  ```text
  decoder_chunk_look_back = 1 #number of encoder chunks to lookback for decoder cross-attention
  ```
