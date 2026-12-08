# nvidia-parakeet-unified-en-0-6b

- Checkpoints: `nvidia/parakeet-unified-en-0.6b`
- Publisher: NVIDIA
- Family: NVIDIA unified FastConformer (buffered)
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value | Note                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| -------------------------- | ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| G1 publicly available      | yes   | Public repo, not gated; `.nemo` file and `from_pretrained` in the card.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| G2 license                 | yes   | NVIDIA Open Model License Agreement (Version Release Date: October 24, 2025): perpetual, worldwide, non-exclusive, no-charge, royalty-free, revocable license to use, create derivative works of and distribute the Model; licensee owns its Derivative Models. Ends on copyright/patent suits or on bypassing a Guardrail; NVIDIA may update the terms; as-is. Fine-tuning and private use allowed                                                                                                                                                                                                                |
| G3 streaming               | yes   | Card: offline and streaming ASR, latency down to 160 ms (buffered streaming).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| G4 local streaming runtime | yes   | NeMo (plain PyTorch) chunked streaming script named in the card; its device selection allows Apple Silicon MPS (on by default) and CPU. No Apple Silicon run is documented                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| G5 fine-tuning path        | no    | One rule for every NeMo record: G5 is yes when (1) the owner's card or docs point to NeMo for training or fine-tuning this model and (2) NeMo's `speech_to_text_finetune.py` supports the model's class and keeps the checkpoint's own encoder config, or an owner recipe trains this architecture in that streaming config. Here (1) fails: the owner's card points to NeMo for inference only ("For now, we provide only inference support for the unified model") and says the unified training pipeline is not released yet, so no owner path trains the unified offline-and-buffered-streaming configuration. |
| P1 native streaming        | yes   | Buffered streaming: the encoder re-runs a fixed 5.6 s left context (constant cost per chunk, set by `left_context_secs`) around each chunk, but the left-context frames are cut off before decoding, and the transducer decodes only the chunk frames with its state carried over, so each piece of output is emitted once. By the author's P1 reading (a fixed overlap recomputed at constant cost, output emitted once) this is native streaming. The cards call the pipeline buffered, not cache-aware (more compute at the same latency).                                                                      |

Commercial and redistribution terms: commercial use allowed ("Models are commercially usable");
redistribution of the Model or Derivative Models allowed if recipients get the agreement and the
notice "Licensed by NVIDIA Corporation under the NVIDIA Open Model License"; licensee may add its
own terms to its modifications.

## Evidence

### G1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/parakeet-unified-en-0.6b/blob/fe53cd885760c96b6a5f51a0bfd362cb4584a98b/README.md`

  ```text
  ASRModel.from_pretrained(model_name="nvidia/parakeet-unified-en-0.6b")
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/parakeet-unified-en-0.6b/blob/fe53cd885760c96b6a5f51a0bfd362cb4584a98b/README.md`

  ```text
  Use of the model is governed by the [NVIDIA Open Model License Agreement]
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
  `https://huggingface.co/nvidia/parakeet-unified-en-0.6b/blob/fe53cd885760c96b6a5f51a0bfd362cb4584a98b/README.md`

  ```text
  offline and streaming speech-to-text applications where latency can be as low as 160ms
  ```

### G4 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/parakeet-unified-en-0.6b/blob/fe53cd885760c96b6a5f51a0bfd362cb4584a98b/README.md`

  ```text
  speech_to_text_streaming_infer_rnnt.py
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_chunked_inference/rnnt/speech_to_text_streaming_infer_rnnt.py#L173-L173`

  ```text
  allow_mps: bool = True  # allow to select MPS device (Apple Silicon M-series GPU)
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_chunked_inference/rnnt/speech_to_text_streaming_infer_rnnt.py#L480-L480`

  ```text
  # decode audio by chunks
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_chunked_inference/rnnt/speech_to_text_streaming_infer_rnnt.py#L553-L553`

  ```text
  # decode only chunk frames
  ```

### G5 — no

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/parakeet-unified-en-0.6b/blob/fe53cd885760c96b6a5f51a0bfd362cb4584a98b/README.md`

  ```text
  For now, we provide only inference support for the unified model.
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/parakeet-unified-en-0.6b/blob/fe53cd885760c96b6a5f51a0bfd362cb4584a98b/README.md#L299`

  ```text
  We will release the unified training pipeline soon.
  ```

### P1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/parakeet-unified-en-0.6b/blob/fe53cd885760c96b6a5f51a0bfd362cb4584a98b/README.md`

  ```text
  supports only buffered streaming (left context is recomputed for each chunk)
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_chunked_inference/rnnt/speech_to_text_streaming_infer_rnnt.py#L532-L533`

  ```text
  # remove left context
                  encoder_output = encoder_output[:, encoder_context.left :]
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_chunked_inference/rnnt/speech_to_text_streaming_infer_rnnt.py#L553-L553`

  ```text
  # decode only chunk frames
  ```

- Source: source code (publisher, NeMo). Read: 2026-12-07. URL:
  `https://github.com/NVIDIA-NeMo/Speech/blob/c9b3e90624198e70c9962ff8e1f7d59dee4f47dc/examples/asr/asr_chunked_inference/rnnt/speech_to_text_streaming_infer_rnnt.py#L557-L557`

  ```text
  prev_batched_state=state,
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/parakeet-unified-en-0.6b/blob/fe53cd885760c96b6a5f51a0bfd362cb4584a98b/README.md#L317-L317`

  ```text
  For streaming inference you can use statfull chunked RNN-T decoding script from NeMo -
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/parakeet-unified-en-0.6b/blob/fe53cd885760c96b6a5f51a0bfd362cb4584a98b/README.md#L359-L359`

  ```text
  For the left context we use 5.6s by default (5.6s was used during the model training)
  ```
