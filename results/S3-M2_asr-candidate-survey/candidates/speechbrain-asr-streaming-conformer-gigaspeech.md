# speechbrain-asr-streaming-conformer-gigaspeech

- Checkpoints: `speechbrain/asr-streaming-conformer-gigaspeech`
- Publisher: SpeechBrain
- Family: SpeechBrain Conformer-Transducer (dynamic chunk training)
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value | Note                                                                                                                                                                                                                               |
| -------------------------- | ----- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G1 publicly available      | yes   | not gated; weights in repo                                                                                                                                                                                                         |
| G2 license                 | yes   | Apache License 2.0                                                                                                                                                                                                                 |
| G3 streaming               | yes   | chunked streaming (dynamic chunk training)                                                                                                                                                                                         |
| G4 local streaming runtime | yes   | SpeechBrain StreamingASR, plain PyTorch on CPU; the SpeechBrain installation doc states macOS support                                                                                                                              |
| G5 fine-tuning path        | yes   | owner recipe, streaming: True; the recipe trains the model from scratch in the same streaming configuration, which counts as yes under the author's decision of 2026-12-07 (fine-tuning the released checkpoint is not documented) |
| P1 native streaming        | yes   | chunk-wise encode and greedy decode                                                                                                                                                                                                |

Commercial and redistribution terms: Apache 2.0 permits commercial use and redistribution of the
work and derivatives, with a copy of the license, notices and a statement of changes (section 4).

## Notes

- G1: the weights are in the repo (`model.ckpt`) and the API reports it is not gated.
- G2: Apache License, Version 2.0 (model card `license: apache-2.0`, the SpeechBrain repo LICENSE
  is the same text). The card names no extra terms. Training-data terms (GigaSpeech) were not
  assessed.
- G4: SpeechBrain `StreamingASR` is plain PyTorch (the card's own example runs `--device=cpu`), so
  it runs on macOS CPU. SpeechBrain's installation doc says it supports Linux-based distributions
  and macOS; no SpeechBrain page names Apple Silicon.
- G5: the owner's recipe trains this exact configuration (`streaming: True`, dynamic chunk
  training). The recipe trains from scratch, in the same streaming configuration the G4 runtime
  streams; initialising from the released checkpoint is not documented by the owner. Counted as yes
  under the author's decision of 2026-12-07 (a from-scratch owner recipe in the same streaming
  configuration counts).
- P1: each audio chunk goes through the encoder once with a carried context and the transducer
  greedy search keeps its hidden state; nothing is decoded twice.

## Evidence

### G1 — yes

- Source: model card metadata (publisher), HF API. Read: 2026-12-07. URL:
  `https://huggingface.co/api/models/speechbrain/asr-streaming-conformer-gigaspeech/revision/2fc0f93164a610745e2293bc52ac006cc4786947`

  ```text
  "gated":false
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/speechbrain/asr-streaming-conformer-gigaspeech/blob/2fc0f93164a610745e2293bc52ac006cc4786947/README.md`

  ```text
  asr_model = StreamingASR.from_hparams("speechbrain/asr-streaming-conformer-gigaspeech")
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/speechbrain/asr-streaming-conformer-gigaspeech/blob/2fc0f93164a610745e2293bc52ac006cc4786947/README.md`

  ```text
  license: apache-2.0
  ```

- Source: license text (publisher). Read: 2026-12-07. URL:
  `https://github.com/speechbrain/speechbrain/blob/c672b6607d195b1fd2bf6e66c4b1eb281798bc02/LICENSE#L66-L68`

  ```text
  2. Grant of Copyright License. Subject to the terms and conditions of
  this License, each Contributor hereby grants to You a perpetual,
  worldwide, non-exclusive, no-charge, royalty-free, irrevocable
  ```

- Source: license text (publisher). Read: 2026-12-07. URL:
  `https://github.com/speechbrain/speechbrain/blob/c672b6607d195b1fd2bf6e66c4b1eb281798bc02/LICENSE#L89-L90`

  ```text
  4. Redistribution. You may reproduce and distribute copies of the
  Work or Derivative Works thereof in any medium, with or without
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/speechbrain/asr-streaming-conformer-gigaspeech/blob/2fc0f93164a610745e2293bc52ac006cc4786947/README.md`

  ```text
  Streaming support makes use of Dynamic Chunk Training.
  ```

### G4 — yes

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/speechbrain/speechbrain/blob/c672b6607d195b1fd2bf6e66c4b1eb281798bc02/pyproject.toml#L8-L8`

  ```text
  description = "All-in-one speech toolkit in pure Python and Pytorch"
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/speechbrain/asr-streaming-conformer-gigaspeech/blob/2fc0f93164a610745e2293bc52ac006cc4786947/README.md`

  ```text
  parser.add_argument("--device", default="cpu")
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/speechbrain/asr-streaming-conformer-gigaspeech/blob/2fc0f93164a610745e2293bc52ac006cc4786947/README.md`

  ```text
  asr = StreamingASR.from_hparams(args.model_source, run_opts={"device": device})
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/speechbrain/speechbrain/blob/c672b6607d195b1fd2bf6e66c4b1eb281798bc02/speechbrain/inference/ASR.py#L1129-L1131`

  ```text
  for chunk in itertools.chain(chunks, final_chunks):
  predicted_words = self.transcribe_chunk(context, chunk, rel_length)
  yield predicted_words[0]
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/speechbrain/speechbrain/blob/c672b6607d195b1fd2bf6e66c4b1eb281798bc02/speechbrain/inference/ASR.py#L1270-L1270`

  ```text
  x = self.mods.enc.forward_streaming(x, context.encoder_context)
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/speechbrain/speechbrain/blob/c672b6607d195b1fd2bf6e66c4b1eb281798bc02/docs/installation.md#L74`

  ```text
  SpeechBrain supports Linux-based distributions and macOS. A solution for windows users can be found
  ```

### G5 — yes

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/speechbrain/speechbrain/blob/c672b6607d195b1fd2bf6e66c4b1eb281798bc02/recipes/GigaSpeech/ASR/transducer/hparams/conformer_transducer.yaml#L77-L77`

  ```text
  streaming: True  # controls all Dynamic Chunk Training
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/speechbrain/speechbrain/blob/c672b6607d195b1fd2bf6e66c4b1eb281798bc02/recipes/GigaSpeech/ASR/transducer/README.md#L34-L34`

  ```text
  python train.py hparams/conformer_transducer.yaml
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/speechbrain/speechbrain/blob/c672b6607d195b1fd2bf6e66c4b1eb281798bc02/recipes/GigaSpeech/ASR/transducer/README.md#L84-L84`

  ```text
  Once your model is trained, you need a few manual steps in order to use it with the
  ```

### P1 — yes

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/speechbrain/speechbrain/blob/c672b6607d195b1fd2bf6e66c4b1eb281798bc02/speechbrain/inference/ASR.py#L1129-L1131`

  ```text
  for chunk in itertools.chain(chunks, final_chunks):
  predicted_words = self.transcribe_chunk(context, chunk, rel_length)
  yield predicted_words[0]
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/speechbrain/speechbrain/blob/c672b6607d195b1fd2bf6e66c4b1eb281798bc02/speechbrain/decoders/transducer.py#L314-L316`

  ```text
  (hyp, _scores, _, _, hidden) = self.transducer_greedy_decode(
  x, context.hidden, return_hidden=True
  )
  ```
