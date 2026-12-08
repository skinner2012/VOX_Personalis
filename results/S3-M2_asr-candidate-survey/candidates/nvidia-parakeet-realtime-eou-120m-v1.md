# nvidia-parakeet-realtime-eou-120m-v1

- Checkpoints: `nvidia/parakeet_realtime_eou_120m-v1`
- Publisher: NVIDIA
- Family: NVIDIA cache-aware FastConformer
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value | Note                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| -------------------------- | ----- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G1 publicly available      | yes   | Public repo, not gated; `.nemo` file and `from_pretrained` in the card.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| G2 license                 | yes   | NVIDIA Open Model License Agreement (Version Release Date: October 24, 2025): perpetual, worldwide, non-exclusive, no-charge, royalty-free, revocable license to use, create derivative works of and distribute the Model; licensee owns its Derivative Models. Ends on copyright/patent suits or on bypassing a Guardrail; NVIDIA may update the terms; as-is. Fine-tuning and private use allowed                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| G3 streaming               | yes   | Card: streaming ASR with EOU detection, latency 80 to 160 ms.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| G4 local streaming runtime | yes   | Owner's cache-aware streaming script feeds audio chunk by chunk; runs on CPU, MPS is a config flag (off by default). The card lists only Linux and NVIDIA GPUs; no Apple Silicon run documented. By default the model stops emitting tokens after the first `<EOU>`; continuous dictation needs `restart_after_tokens` set to `<EOU>` and `<EOB>` in the streaming script.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| G5 fine-tuning path        | yes   | One rule for every NeMo record: G5 is yes when (1) the owner's card or docs point to NeMo for training or fine-tuning this model and (2) NeMo's `speech_to_text_finetune.py` supports the model's class and keeps the checkpoint's own encoder config, or an owner recipe trains this architecture in that streaming config. Here (recipe branch): (1) the owner's NeMo EOU README names this checkpoint as the example result; (2) the README's training command runs `speech_to_text_rnnt_eou_train.py` with `++init_from_nemo_model` and `att_context_size=[70,1]`, but it sets `CONFIG_NAME=fastconformer_transducer_bpe_streaming_xlarge` and starts from nemotron-0.6b (L231, L242); it never names the 17-layer `_large.yaml`. The tie to this checkpoint is three lines: the README L3 "(e.g., [nvidia/parakeet_realtime_eou_120m-v1]", the `_large.yaml` header "large size (~120M)" (L1) and card L65 "17 encoder layers (attention context = [70,1])". The card itself has no training sentence (it only says to install NeMo and loads the model with `ASRModel`, L116), so condition (a) rests on the README line. The tutorial starts from another base model, and the training manifests need `sou_time` and `eou_time` labels (an EOU manifest), which plain transcript data lacks. |
| P1 native streaming        | yes   | Cache-aware streaming FastConformer; each frame processed once.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |

Commercial and redistribution terms: commercial use allowed ("Models are commercially usable");
redistribution of the Model or Derivative Models allowed if recipients get the agreement and the
notice "Licensed by NVIDIA Corporation under the NVIDIA Open Model License"; licensee may add its
own terms to its modifications.

## Evidence

### G1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/blob/a7e2b4629593dce0ec19f600e00e9904353fda2d/README.md`

  ```text
  ASRModel.from_pretrained(model_name="nvidia/parakeet_realtime_eou_120m-v1")
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/blob/a7e2b4629593dce0ec19f600e00e9904353fda2d/README.md`

  ```text
  [NVIDIA Open Model License](https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/) <br>
  ```

- Source: license text (publisher; Wayback snapshot of 2026-12-03, version released 2025-10-24).
  Read: 2026-12-07. URL:
  `http://web.archive.org/web/20261203011140/https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/`

  ```text
  Models are commercially usable.
  ```

- Source: license text (publisher; Wayback snapshot of 2026-12-03, version released 2025-10-24).
  Read: 2026-12-07. URL:
  `http://web.archive.org/web/20261203011140/https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/`

  ```text
  You are free to create and distribute Derivative Models.
  ```

- Source: license text (publisher; Wayback snapshot of 2026-12-03, version released 2025-10-24).
  Read: 2026-12-07. URL:
  `http://web.archive.org/web/20261203011140/https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/`

  ```text
  Version Release Date: October 24, 2025
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/blob/a7e2b4629593dce0ec19f600e00e9904353fda2d/README.md`

  ```text
  is a streaming speech recognition model that also performs end-of-utterance
  ```

### G4 — yes

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_cache_aware_streaming_infer.py#L167-L167`

  ```text
  allow_mps: bool = False  # allow to select MPS device (Apple Silicon M-series GPU)
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_cache_aware_streaming/speech_to_text_cache_aware_streaming_infer.py#L269-L269`

  ```text
  for step_num, (chunk_audio, chunk_lengths) in enumerate(streaming_buffer_iter):
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/README.md#L312-L312`

  ```text
  with `speech_to_text_cache_aware_streaming_infer.py`.
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/README.md#L302-L302`

  ```text
  by default it stops emitting tokens after the first `<EOU>`.
  ```

### G5 — yes

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/README.md#L3-L3`

  ```text
  (e.g., [nvidia/parakeet_realtime_eou_120m-v1]
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/README.md#L247-L247`

  ```text
  ++init_from_nemo_model=$PRETRAINED_NEMO \
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/conf/asr_eou/fastconformer_transducer_bpe_streaming_large.yaml#L186-L186`

  ```text
  att_context_size: [70, 1] # -1 means unlimited context
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/README.md#L89-L90`

  ```text
  "sou_time": 0.2,  # start of utterance time, in seconds
      "eou_time": 1.5,  # end of utterance time, in seconds
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/blob/a7e2b4629593dce0ec19f600e00e9904353fda2d/README.md#L116`

  ```text
  asr_model = nemo_asr.models.ASRModel.from_pretrained(model_name="nvidia/parakeet_realtime_eou_120m-v1")
  ```

- Source: official documentation (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/NeMo/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/README.md#L240-L240`

  ```text
  SCRIPT=${NEMO_PATH}/examples/asr/asr_eou/speech_to_text_rnnt_eou_train.py
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/conf/asr_eou/fastconformer_transducer_bpe_streaming_large.yaml#L1-L1`

  ```text
  # It contains the default values for training a cache-aware streaming FastConformer-Transducer ASR+EOU model, large size (~120M) with sub-word encoding.
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/blob/a7e2b4629593dce0ec19f600e00e9904353fda2d/README.md#L65`

  ```text
  **Network Architecture:** cache-aware streaming FastConformer [2] with 17 encoder layers (attention context = [70,1]) and RNNT decoder. <br>
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/README.md#L242-L242`

  ```text
  CONFIG_NAME=fastconformer_transducer_bpe_streaming_xlarge
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/README.md#L231-L231`

  ```text
  PRETRAINED_NEMO=/path/to/nemotron-speech-streaming-en-0.6b.nemo
  ```

### P1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/blob/a7e2b4629593dce0ec19f600e00e9904353fda2d/README.md`

  ```text
  cache-aware streaming FastConformer [2] with 17 encoder layers (attention context = [70,1])
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_eou/README.md#L312-L312`

  ```text
  `transcribe()` runs batched cache-aware streaming over the audio
  ```
