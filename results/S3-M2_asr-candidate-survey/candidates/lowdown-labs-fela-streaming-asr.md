# lowdown-labs-fela-streaming-asr

- Checkpoints: `lowdown-labs/fela-streaming-asr`
- Publisher: lowdown-labs (Lowdown Labs)
- Family: Lowdown Labs FELA (Fourier Neural Operator streaming CTC)
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value   | Note                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| -------------------------- | ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G1 publicly available      | yes     | model.safetensors in a public, ungated repo                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| G2 license                 | yes     | Lowdown Labs Lovely License 1.0 = CC BY-NC 4.0 AND Hippocratic License 3.0 (module set bds, cl, eco, extr, ffd, law, media, mil, my, soc, sup, sv, usta); share and adapt for non-commercial purposes with attribution; the Hippocratic ethical-use terms apply too                                                                                                                                                                                                                                                               |
| G3 streaming               | unclear | not verified: that the shipped code streams: stream_logits in fela_ctc2.py calls b.forward_chunk on each block, but no file in the repo at c513220c5b6460614400c4a8a8aea48fae87f744 defines forward_chunk (the .py files were searched; model_cpu_gpt2.py CPUGPTBlock has only forward and step); stream_logits takes the whole waveform, and features() normalises by whole-utterance mean and std before chunking. The card claim is not backed by the shipped code                                                             |
| G4 local streaming runtime | unclear | not verified: no source or doc feeds live audio chunk by chunk (quickstart takes a whole waveform and builds features for all of it first) and none states macOS or Apple Silicon (card: measured on an x86 server CPU); the named fela_server repo was not read                                                                                                                                                                                                                                                                  |
| G5 fine-tuning path        | yes     | owner's train.py (adapted from the script that produced the streaming checkpoint) trains this CTC model with --init_from for continuing from weights; it sets the device to cuda                                                                                                                                                                                                                                                                                                                                                  |
| P1 native streaming        | unclear | not verified: state carried across chunks, greedy CTC per chunk and output equal to the offline forward: stream_logits in fela_ctc2.py calls b.forward_chunk on each block, but no file in the repo at c513220c5b6460614400c4a8a8aea48fae87f744 defines forward_chunk (the .py files were searched; model_cpu_gpt2.py CPUGPTBlock has only forward and step); stream_logits takes the whole waveform, and features() normalises by whole-utterance mean and std before chunking. The card claim is not backed by the shipped code |

Commercial and redistribution terms: Commercial use is not granted: commercial licenses are sold
separately by Lowdown Labs. Sharing and adapting is allowed for non-commercial purposes with
attribution; Hippocratic License 3.0 ethical-use terms apply to all users.

## Evidence

### G1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lowdown-labs/fela-streaming-asr/blob/c513220c5b6460614400c4a8a8aea48fae87f744/README.md`

  ```text
  - Weights ship as `model.safetensors` (no pickle code execution risk). `config.json` holds
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lowdown-labs/fela-streaming-asr/blob/c513220c5b6460614400c4a8a8aea48fae87f744/README.md`

  ```text
  Released under the Lowdown Labs Lovely License 1.0 (CC BY-NC 4.0 + Hippocratic License 3.0). See `LICENSE`.
  ```

- Source: license file (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lowdown-labs/fela-streaming-asr/blob/c513220c5b6460614400c4a8a8aea48fae87f744/LICENSE`

  ```text
  SPDX-License-Identifier: CC-BY-NC-4.0 AND LicenseRef-Hippocratic-3.0
  ```

- Source: license file (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lowdown-labs/fela-streaming-asr/blob/c513220c5b6460614400c4a8a8aea48fae87f744/LICENSE`

  ```text
  Commercial licensing. The grant below is non-commercial only. Commercial licenses are
  sold separately by Lowdown Labs on a per-customer basis. To use this work, its weights, or
  its outputs for any commercial purpose, contact Lowdown Labs to purchase a commercial
  ```

- Source: license file (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lowdown-labs/fela-streaming-asr/blob/c513220c5b6460614400c4a8a8aea48fae87f744/LICENSE`

  ```text
  You may share and adapt this work for non-commercial purposes, with attribution to
  ```

### G3 — unclear

- not verified: that the shipped code streams: stream_logits in fela_ctc2.py calls b.forward_chunk
  on each block, but no file in the repo at c513220c5b6460614400c4a8a8aea48fae87f744 defines
  forward_chunk (the .py files were searched; model_cpu_gpt2.py CPUGPTBlock has only forward and
  step); stream_logits takes the whole waveform, and features() normalises by whole-utterance mean
  and std before chunking. The card claim is not backed by the shipped code. Sources read:

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lowdown-labs/fela-streaming-asr/blob/c513220c5b6460614400c4a8a8aea48fae87f744/README.md`

  ```text
  This model transcribes speech to text as it arrives, on a CPU, with memory that stays
  flat no matter how long the stream runs.
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lowdown-labs/fela-streaming-asr/blob/c513220c5b6460614400c4a8a8aea48fae87f744/fela_ctc2.py#L163-L164`

  ```text
      def stream_logits(self, wav, frame_chunk=100, reset_frames=0):
          x = self.features(wav)
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lowdown-labs/fela-streaming-asr/blob/c513220c5b6460614400c4a8a8aea48fae87f744/fela_ctc2.py#L144-L145`

  ```text
          m = (m - m.mean(dim=(1, 2), keepdim=True)) / (
              m.std(dim=(1, 2), keepdim=True) + 1e-5
  ```

### G4 — unclear

- not verified: no source or doc feeds live audio chunk by chunk (quickstart takes a whole waveform
  and builds features for all of it first) and none states macOS or Apple Silicon (card: measured on
  an x86 server CPU); the named fela_server repo was not read.

### G5 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lowdown-labs/fela-streaming-asr/blob/c513220c5b6460614400c4a8a8aea48fae87f744/README.md`

  ```text
  streaming 64.4M checkpoint (FNO, bpe256, 460 h). `train.py` in this repo adapts it
  ```

- Source: source code. Read: 2026-12-07. URL:
  `https://huggingface.co/lowdown-labs/fela-streaming-asr/blob/c513220c5b6460614400c4a8a8aea48fae87f744/train.py`

  ```text
  ap.add_argument("--init_from", type=str, default="")
  ```

### P1 — unclear

- not verified: state carried across chunks, greedy CTC per chunk and output equal to the offline
  forward: stream_logits in fela_ctc2.py calls b.forward_chunk on each block, but no file in the
  repo at c513220c5b6460614400c4a8a8aea48fae87f744 defines forward_chunk (the .py files were
  searched; model_cpu_gpt2.py CPUGPTBlock has only forward and step); stream_logits takes the whole
  waveform, and features() normalises by whole-utterance mean and std before chunking. The card
  claim is not backed by the shipped code. Sources read:

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lowdown-labs/fela-streaming-asr/blob/c513220c5b6460614400c4a8a8aea48fae87f744/README.md`

  ```text
  streaming mode each block carries a bounded context, so memory is constant regardless
  of stream length, and the streaming output matches the offline forward exactly. That is
  ```

- Source: source code. Read: 2026-12-07. URL:
  `https://huggingface.co/lowdown-labs/fela-streaming-asr/blob/c513220c5b6460614400c4a8a8aea48fae87f744/fela_ctc2.py`

  ```text
  for l, b in enumerate(self.blocks):
  xc, states[l] = b.forward_chunk(xc, states[l])
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lowdown-labs/fela-streaming-asr/blob/c513220c5b6460614400c4a8a8aea48fae87f744/fela_ctc2.py#L163-L164`

  ```text
      def stream_logits(self, wav, frame_chunk=100, reset_frames=0):
          x = self.features(wav)
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lowdown-labs/fela-streaming-asr/blob/c513220c5b6460614400c4a8a8aea48fae87f744/fela_ctc2.py#L144-L145`

  ```text
          m = (m - m.mean(dim=(1, 2), keepdim=True)) / (
              m.std(dim=(1, 2), keepdim=True) + 1e-5
  ```
