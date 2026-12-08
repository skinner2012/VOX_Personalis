# nvidia-nemotron-labs-unified-asr-0-6b

- Checkpoints: `nvidia/nemotron-labs-unified-asr-0.6b`
- Publisher: NVIDIA
- Family: NVIDIA unified FastConformer (buffered)
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value | Note                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| -------------------------- | ----- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G1 publicly available      | yes   | Public repo, not gated; `.nemo` file and `from_pretrained` in the card.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| G2 license                 | yes   | OpenMDW License Agreement, version 1.1 (OpenMDW-1.1): permission to deal in the Model Materials without restriction under all copyright, patent, database and trade secret rights; distributing requires the agreement and notices; rights end if the licensee sues over patent or copyright infringement by the Model Materials (unless a counter-suit); no restriction on outputs; as-is. Fine-tuning and private use allowed; repo ships LICENSE.md with this text                                                                                                                                                                                                                                                                               |
| G3 streaming               | yes   | Card: one checkpoint for offline and streaming, latency 160 to 2080 ms.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| G4 local streaming runtime | yes   | NeMo (plain PyTorch) chunked streaming script named in the card; its device selection allows Apple Silicon MPS (on by default) and CPU. No Apple Silicon run is documented; the card passes `target_lang` to the same script                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| G5 fine-tuning path        | no    | One rule for every NeMo record: G5 is yes when (1) the owner's card or docs point to NeMo for training or fine-tuning this model and (2) NeMo's `speech_to_text_finetune.py` supports the model's class and keeps the checkpoint's own encoder config, or an owner recipe trains this architecture in that streaming config. Here (1) fails: the owner's card points to NeMo for inference only ("For now, we provide only inference support for the unified model"), and says the buffered pipeline recomputes the left context "in order to keep training and inference conditions matched", so a fine-tune outside the unified training would not train this streaming configuration; no released unified training pipeline or recipe was found. |
| P1 native streaming        | yes   | Buffered streaming: the encoder re-runs a fixed 5.6 s left context (constant cost per chunk, set by `left_context_secs`) around each chunk, but the left-context frames are cut off before decoding, and the transducer decodes only the chunk frames with its state carried over, so each piece of output is emitted once. By the author's P1 reading (a fixed overlap recomputed at constant cost, output emitted once) this is native streaming. The cards call the pipeline buffered, not cache-aware (more compute at the same latency).                                                                                                                                                                                                       |

Commercial and redistribution terms: no commercial restriction ("without restriction");
redistribution allowed if the agreement and the copyright and origin notices come with it; outputs
unrestricted.

## Evidence

### G1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-labs-unified-asr-0.6b/blob/023ce907267a09a308a5cb69239447cb3d0c1597/README.md`

  ```text
  ASRModel.from_pretrained(model_name="nvidia/nemotron-labs-unified-asr-0.6b")
  ```

### G2 — yes

- Source: license file (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-labs-unified-asr-0.6b/blob/023ce907267a09a308a5cb69239447cb3d0c1597/LICENSE.md`

  ```text
  OpenMDW License Agreement, version 1.1 (OpenMDW-1.1)
  ```

- Source: license file (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-labs-unified-asr-0.6b/blob/023ce907267a09a308a5cb69239447cb3d0c1597/LICENSE.md`

  ```text
  free of charge, to deal in the Model Materials without restriction, including
  ```

- Source: license file (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-labs-unified-asr-0.6b/blob/023ce907267a09a308a5cb69239447cb3d0c1597/LICENSE.md`

  ```text
  If you distribute any portion of the Model Materials, you shall retain in your
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-labs-unified-asr-0.6b/blob/023ce907267a09a308a5cb69239447cb3d0c1597/README.md`

  ```text
  a single unified model covers both offline and streaming inference
  ```

### G4 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-labs-unified-asr-0.6b/blob/023ce907267a09a308a5cb69239447cb3d0c1597/README.md`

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
  `https://huggingface.co/nvidia/nemotron-labs-unified-asr-0.6b/blob/023ce907267a09a308a5cb69239447cb3d0c1597/README.md`

  ```text
  For now, we provide only inference support for the unified model.
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-labs-unified-asr-0.6b/blob/023ce907267a09a308a5cb69239447cb3d0c1597/README.md#L639`

  ```text
  so the left context has to be recomputed at each step in order to keep training and inference conditions matched.
  ```

### P1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-labs-unified-asr-0.6b/blob/023ce907267a09a308a5cb69239447cb3d0c1597/README.md`

  ```text
  pipeline is **buffered**, not cache-aware: the left context is recomputed at every chunk step.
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
  `https://huggingface.co/nvidia/nemotron-labs-unified-asr-0.6b/blob/023ce907267a09a308a5cb69239447cb3d0c1597/README.md#L665-L665`

  ```text
  For streaming inference you can use the stateful chunked RNN-T decoding script from NeMo -
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-labs-unified-asr-0.6b/blob/023ce907267a09a308a5cb69239447cb3d0c1597/README.md#L625-L625`

  ```text
  For the left context we use 5.6s by default (5.6s was used during model training)
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/nvidia/nemotron-labs-unified-asr-0.6b/blob/023ce907267a09a308a5cb69239447cb3d0c1597/README.md#L620-L620`

  ```text
  the initial tokens are already emitted and cannot be revised.
  ```
