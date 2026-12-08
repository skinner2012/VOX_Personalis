# steveeeeeeen-cohere-streaming

- Checkpoints: `Steveeeeeeen/cohere-streaming`
- Publisher: Steveeeeeeen (Hugging Face user; GitHub account Deep-unlearning links to it)
- Family: Steveeeeeeen Cohere Streaming (cache-aware FastConformer student of Cohere Transcribe)
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value | Note                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| -------------------------- | ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| G1 publicly available      | yes   | student.safetensors in a public, ungated repo; the card says inference needs no token and does not download the original Cohere weights                                                                                                                                                                                                                                                                                              |
| G2 license                 | yes   | Apache-2.0 (card front matter, LICENSE file, license section); the base model CohereLabs/cohere-transcribe-03-2026 is Apache-2.0 per the card (its own gating was not checked)                                                                                                                                                                                                                                                       |
| G3 streaming               | yes   | cache-aware streaming encoder fed 80 ms chunks; partial transcript after each step()                                                                                                                                                                                                                                                                                                                                                 |
| G4 local streaming runtime | yes   | owner's model.py (shipped in the checkpoint): plain PyTorch, default device cuda, then mps, then cpu; reset()/step(chunk)/finish() feed 80 ms chunks                                                                                                                                                                                                                                                                                 |
| G5 fine-tuning path        | yes   | the card points to the smol-audio example (compatible with this checkpoint); its train.py distills the cache-aware student with sampled lookaheads; same owner: the Hugging Face profile of Steveeeeeeen lists the GitHub account Deep-unlearning and that GitHub profile (Steven Zheng) links back to huggingface.co/Steveeeeeeen (archived snapshots, cited below); training and teacher labeling need the gated Cohere base model |
| P1 native streaming        | no    | the default streaming output (partials=aed) re-runs the decoder over all accumulated encoder states every 320 ms, and the final transcript re-encodes the whole utterance at 1.12 s lookahead with 4-beam search; the encoder itself is cache-aware; a partials='ctc' option exists that emits from the CTC head without decoder re-runs, but the card's results use the second pass                                                 |

Commercial and redistribution terms: Apache 2.0: commercial use, modification and redistribution
allowed with the license text and notices kept.

## Evidence

### G1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/Steveeeeeeen/cohere-streaming/blob/ffceb4a0106d9038ee12dcf3bd6ec1b404e344ee/README.md`

  ```text
  Inference loads the weights and processor from this public repository without an authentication token;
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/Steveeeeeeen/cohere-streaming/blob/ffceb4a0106d9038ee12dcf3bd6ec1b404e344ee/README.md`

  ```text
  license: apache-2.0
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/Steveeeeeeen/cohere-streaming/blob/ffceb4a0106d9038ee12dcf3bd6ec1b404e344ee/README.md`

  ```text
  Apache-2.0, like the base model [CohereLabs/cohere-transcribe-03-2026]
  ```

- Source: license file (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/Steveeeeeeen/cohere-streaming/blob/ffceb4a0106d9038ee12dcf3bd6ec1b404e344ee/LICENSE`

  ```text
  Apache License
  Version 2.0, January 2004
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/Steveeeeeeen/cohere-streaming/blob/ffceb4a0106d9038ee12dcf3bd6ec1b404e344ee/README.md`

  ```text
  Words appear while the person is speaking.
  ```

### G4 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/Steveeeeeeen/cohere-streaming/blob/ffceb4a0106d9038ee12dcf3bd6ec1b404e344ee/README.md`

  ```text
  The loader chooses CUDA, Apple Metal, or CPU.
  ```

- Source: source code. Read: 2026-12-07. URL:
  `https://huggingface.co/Steveeeeeeen/cohere-streaming/blob/ffceb4a0106d9038ee12dcf3bd6ec1b404e344ee/model.py`

  ```text
  if torch.backends.mps.is_available():
  return "mps"
  ```

- Source: source code. Read: 2026-12-07. URL:
  `https://huggingface.co/Steveeeeeeen/cohere-streaming/blob/ffceb4a0106d9038ee12dcf3bd6ec1b404e344ee/model.py`

  ```text
  def step(self, audio: np.ndarray) -> str:
  """Feed an 80 ms chunk of 16 kHz audio and return the transcript so far."""
  ```

### G5 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/Steveeeeeeen/cohere-streaming/blob/ffceb4a0106d9038ee12dcf3bd6ec1b404e344ee/README.md`

  ```text
  remains compatible with this checkpoint.
  ```

- Source: documentation (owner's GitHub repo). Read: 2026-12-07. URL:
  `https://github.com/Deep-unlearning/smol-audio/blob/e1b6a56262f442a4a111c4195670c3f0055d333e/cohere_transcribe_streaming/README.md#L38-L38`

  ```text
  - `train.py`: distill the student and save checkpoints.
  ```

- Source: source code. Read: 2026-12-07. URL:
  `https://github.com/Deep-unlearning/smol-audio/blob/e1b6a56262f442a4a111c4195670c3f0055d333e/cohere_transcribe_streaming/train.py#L1-L1`

  ```text
  """Train a streaming student from Cohere's offline transcripts and encoder states.
  ```

- Source: Hugging Face profile page (archived snapshot). Read: 2026-12-07. URL:
  `https://web.archive.org/web/20261018033151/https://huggingface.co/Steveeeeeeen`

  ```text
  Deep-unlearning
  ```

- Source: GitHub profile page (archived snapshot). Read: 2026-12-07. URL:
  `https://web.archive.org/web/20261001132438/https://github.com/Deep-unlearning`

  ```text
  Deep-unlearning (Steven Zheng) · GitHub
  ```

- Source: GitHub profile page (archived snapshot). Read: 2026-12-07. URL:
  `https://web.archive.org/web/20261001132438/https://github.com/Deep-unlearning`

  ```text
  https://huggingface.co/Steveeeeeeen
  ```

### P1 — no

- Source: source code. Read: 2026-12-07. URL:
  `https://huggingface.co/Steveeeeeeen/cohere-streaming/blob/ffceb4a0106d9038ee12dcf3bd6ec1b404e344ee/model.py`

  ```text
  partials: str = "aed",
  ```

- Source: source code. Read: 2026-12-07. URL:
  `https://huggingface.co/Steveeeeeeen/cohere-streaming/blob/ffceb4a0106d9038ee12dcf3bd6ec1b404e344ee/model.py`

  ```text
  states = torch.cat(self._states, dim=1)
  hypothesis = self._aed(states, max_new=24)
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/Steveeeeeeen/cohere-streaming/blob/ffceb4a0106d9038ee12dcf3bd6ec1b404e344ee/README.md`

  ```text
  re-encoded at 1.12 s lookahead and decoded with a 4-beam search, about 0.3 s after the speaker stops.
  ```
