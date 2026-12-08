# visai-openspeech-streaming-flash-preview

- Checkpoints: `VISAI-AI/visai-openspeech-streaming-flash-preview`
- Publisher: VISAI AI
- Family: VISAI AI OpenSpeech FastConformer (chunked cache-aware, CTC and streaming decoder)
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value   | Note                                                                                                                                                                                                                  |
| -------------------------- | ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G1 publicly available      | unclear | not verified: approval of access requests is not evidenced; the API reports gated "manual" and the gate needs a login, shared contact information, conditions the record never read, and VISAI approving each request |
| G2 license                 | yes     | CC BY-SA 4.0                                                                                                                                                                                                          |
| G3 streaming               | yes     | live streaming over WebSocket                                                                                                                                                                                         |
| G4 local streaming runtime | unclear | not verified: macOS untested by owner                                                                                                                                                                                 |
| G5 fine-tuning path        | unclear | not verified: no training code released                                                                                                                                                                               |
| P1 native streaming        | yes     | chunk encoder with carried cache                                                                                                                                                                                      |

Commercial and redistribution terms: CC BY-SA 4.0 permits commercial use and redistribution. The
card adds: when sharing the model or a derived model, credit 'VISAI OpenSpeech by VISAI AI' with a
link, say whether changes were made, and release shared derived models under CC BY-SA 4.0 (or a
compatible license).

## Notes

- G1: the repo is gated with manual approval (API `gated: manual`); the page says the conditions
  must be accepted to read the files. The raw README returns 401, but the rendered card page at
  the pinned revision is readable and is quoted here. The owner's server README (pinned commit)
  still says 'The model repositories are public, so no account or token is needed', which no
  longer matches. Not counted as yes: the rule covers a gate that needs accepting terms
  only, and the Hugging Face docs say a manually approved gate needs the authors to approve each
  request, which is not evidenced.
- G2: Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0), stated on the card
  (the paper's own license line, CC BY 4.0, covers the paper only). Private use of fine-tuned
  weights that are not shared has no ShareAlike duty.
- G4: the owner's server (Apache 2.0 code) runs the streaming graphs with ONNX Runtime and falls
  back to `CPUExecutionProvider` when no GPU is present. The macOS half is the unproven part.
- P1: the streaming encoder keeps a key-value and convolution cache and takes one chunk per call;
  the streaming decoder appends cross-attention keys and values and keeps its self-attention
  cache. Model card: this is a research preview; the streaming decoder restarts at pauses.
- Checkpoint languages: Thai, English and Chinese.
- G4 not verified: a statement or test that the owner's ONNX Runtime server (or these ONNX graphs)
  streams on macOS or Apple Silicon: the owner README says macOS 'may work for CPU but is not
  tested'; no macOS run found.
- G5 not verified: owner training or fine-tuning code: the paper describes pre-training and the
  streaming stages but lists only the weights and an inference server as releases, and the server
  repo holds no trainer.

## Evidence

### G1 — unclear

- not verified: VISAI approving access: the API reports gated "manual", the gate needs a Hugging
  Face login, sharing contact information and accepting conditions the record never read, and the
  Hugging Face docs say manually gated requests have to be approved manually by the authors; the
  rule counts gated downloads that need accepting terms only, and approval is not evidenced. Sources
  read:

- Source: model card metadata (publisher), HF API. Read: 2026-12-07. URL:
  `https://huggingface.co/api/models/VISAI-AI/visai-openspeech-streaming-flash-preview/revision/e6e92c553135fd87a45180cd0338ea073e3d6404`

  ```text
  "gated":"manual"
  ```

- Source: model page (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/VISAI-AI/visai-openspeech-streaming-flash-preview/tree/e6e92c553135fd87a45180cd0338ea073e3d6404`

  ```text
  You need to agree to share your Hugging Face information to access this model
  ```

- Source: paper (publisher). URL: `https://arxiv.org/abs/2611.41102v2`. Read: 2026-12-07.

  ```text
  We release the weights
  ```

- Source: official documentation (Hugging Face). Read: 2026-12-07. URL:
  `https://github.com/huggingface/hub-docs/blob/517148e51c458d256e555552292e2687be5d95c7/docs/hub/models-gated.md#L190`

  ```text
  Otherwise, the requests have to be approved manually by the authors, which can take more time.
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/VISAI-AI/visai-openspeech-streaming-flash-preview/blob/e6e92c553135fd87a45180cd0338ea073e3d6404/README.md`

  ```text
  CC BY-SA 4.0. When you share this model, or a model fine-tuned or otherwise
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/VISAI-AI/visai-openspeech-streaming-flash-preview/blob/e6e92c553135fd87a45180cd0338ea073e3d6404/README.md`

  ```text
  CC BY-SA 4.0 (or a BY-SA compatible license) and keep this credit.
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/VISAI-AI/visai-openspeech-streaming-flash-preview/blob/e6e92c553135fd87a45180cd0338ea073e3d6404/README.md`

  ```text
  Open Thai, English and Chinese speech recognition that transcribes live audio as it arrives.
  ```

### G4 — unclear

- not verified: a statement or test that the owner's ONNX Runtime server (or these ONNX graphs)
  streams on macOS or Apple Silicon: the owner README says macOS 'may work for CPU but is not
  tested'; no macOS run found. Sources read:

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/visai-ai/visai-openspeech-inference-server/blob/b8267a63330d70d369c2fe6846fece6ea7aa8eac/README.md#L309-L309`

  ```text
  Requirements: Linux x86_64 (macOS and Windows may work for CPU but are not tested),
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/visai-ai/visai-openspeech-inference-server/blob/b8267a63330d70d369c2fe6846fece6ea7aa8eac/speech_server/stream.py#L271-L271`

  ```text
  new += self._run_chunk(m)
  ```

### G5 — unclear

- not verified: owner training or fine-tuning code: the paper describes pre-training and the
  streaming stages but lists only the weights and an inference server as releases, and the server
  repo holds no trainer. Sources read:

- Source: paper (publisher). URL: `https://arxiv.org/abs/2611.41102v2`. Read: 2026-12-07.

  ```text
  We release the weights and an ONNX inference server that supports word boosting
  ```

### P1 — yes

- Source: paper (publisher). URL: `https://arxiv.org/abs/2611.41102v2`. Read: 2026-12-07.

  ```text
  keeps a key-value and convolution cache for each stream and processes one chunk per call,
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/visai-ai/visai-openspeech-inference-server/blob/b8267a63330d70d369c2fe6846fece6ea7aa8eac/speech_server/stream.py#L269-L271`

  ```text
  while len(self.pending) >= step:
  m, self.pending = self.pending[:step], self.pending[step:]
  new += self._run_chunk(m)
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/visai-ai/visai-openspeech-inference-server/blob/b8267a63330d70d369c2fe6846fece6ea7aa8eac/speech_server/stream.py#L362-L363`

  ```text
  self.k = k if self.k is None else np.concatenate([self.k, k], 3)
  self.v = v if self.v is None else np.concatenate([self.v, v], 3)
  ```
