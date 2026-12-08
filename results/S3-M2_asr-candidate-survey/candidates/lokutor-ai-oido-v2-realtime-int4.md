# lokutor-ai-oido-v2-realtime-int4

- Checkpoints: `lokutor-ai/oido-v2-realtime-int4`
- Publisher: lokutor-ai (Lokutor, Hashing Works S.L.L.)
- Family: lokutor-ai Oido (Conformer CTC fine-tune of NVIDIA stt_en_conformer_ctc_small, TNM1
  format)
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value   | Note                                                                                                                                                                                                                                                                                                                                                                                                                       |
| -------------------------- | ------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G1 publicly available      | yes     | weights (.tnm files in the owner's TNM1 inference format) are downloadable from the public repo; they are quantized, not PyTorch or safetensors                                                                                                                                                                                                                                                                            |
| G2 license                 | yes     | the card at the pinned revision says CC-BY-SA-4.0; the owner's GitHub models/LICENSE-WEIGHTS (current commit) says the same files are CC BY-NC-SA 4.0 plus Lokutor's terms (TERMS.md) from its commit on, while copies released earlier keep CC-BY-SA-4.0; which applies to the HF copy is not stated; both allow adapting and personal use; base model NVIDIA stt_en_conformer_ctc_small is CC-BY-4.0                     |
| G3 streaming               | yes     | encoder runs on chunks of audio as it arrives and shows partial text                                                                                                                                                                                                                                                                                                                                                       |
| G4 local streaming runtime | yes     | owner's host engine: C code built by the Makefile into libtinyasr.dylib, loaded by pytasr.py; live_demo.py feeds the microphone to the engine in streaming mode on a laptop; macOS naming only, Apple Silicon not stated                                                                                                                                                                                                   |
| G5 fine-tuning path        | unclear | not verified: fine-tuning THIS checkpoint with owner code: train/train_nemo_stream.py starts from NVIDIA's state_dict_plain.pt (--nemo) and its --init reads a training checkpoint, while only the quantized .tnm export is published (tnm_read.py dequantizes it only to verify the export and for parity checks); no owner code is shown training from the published .tnm. The entries below are context, not sufficient |
| P1 native streaming        | yes     | chunked encoder with fixed-size caches and CTC greedy output per chunk; no re-decoding of earlier audio is described                                                                                                                                                                                                                                                                                                       |

Commercial and redistribution terms: Card (CC-BY-SA-4.0): commercial use and redistribution allowed
with attribution and share-alike. GitHub LICENSE-WEIGHTS/TERMS.md (CC BY-NC-SA 4.0 plus terms): no
commercial use without a written Lokutor license (includes internal business use); adaptations stay
under the same license; no training of commercial models on its outputs.

## Evidence

### G1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lokutor-ai/oido-v2-realtime-int4/blob/7cd4c5a5e942e691a572000b1952386c9fad5c80/README.md`

  ```text
  hf download lokutor-ai/oido-v2-realtime-int4 --local-dir models/v2
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lokutor-ai/oido-v2-realtime-int4/blob/7cd4c5a5e942e691a572000b1952386c9fad5c80/README.md`

  ```text
  license: cc-by-sa-4.0
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lokutor-ai/oido-v2-realtime-int4/blob/7cd4c5a5e942e691a572000b1952386c9fad5c80/README.md`

  ```text
  AMI, VCTK, VoxPopuli English and OpenSLR 70/83. Because the data include share-alike corpora, the models are released under **CC-BY-SA-4.0**. The engine and firmware are GPLv3.
  ```

- Source: license file (publisher). Read: 2026-12-07. URL:
  `https://github.com/lokutor-ai/oido/blob/c8d60325ba8bffd4bad65a9ac63c713ee64d1aae/models/LICENSE-WEIGHTS#L55-L56`

  ```text
  From the commit that adds this text, all the files in section 1 are released under CC BY-NC-SA 4.0 with Lokutor's
  terms. Copies released before it keep the license they were released under: CC-BY-SA-4.0 for nemo4.tnm, oido_stream.tnm,
  ```

- Source: license file (publisher). Read: 2026-12-07. URL:
  `https://github.com/lokutor-ai/oido/blob/c8d60325ba8bffd4bad65a9ac63c713ee64d1aae/models/TERMS.md#L22-L22`

  ```text
  Research, education, personal and hobby projects are welcome under these terms.
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lokutor-ai/oido-v2-realtime-int4/blob/7cd4c5a5e942e691a572000b1952386c9fad5c80/README.md`

  ```text
  default chunk 8 and left context 64 encoder frames.
  ```

### G4 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lokutor-ai/oido-v2-realtime-int4/blob/7cd4c5a5e942e691a572000b1952386c9fad5c80/README.md`

  ```text
  cd esp32/host && make && python live_demo.py --model models/v2/oido_v2a.tnm
  ```

- Source: source code. Read: 2026-12-07. URL:
  `https://github.com/lokutor-ai/oido/blob/c8d60325ba8bffd4bad65a9ac63c713ee64d1aae/esp32/host/pytasr.py#L5-L5`

  ```text
  _lib = ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)), "libtinyasr.dylib"))
  ```

- Source: source code. Read: 2026-12-07. URL:
  `https://github.com/lokutor-ai/oido/blob/c8d60325ba8bffd4bad65a9ac63c713ee64d1aae/esp32/host/Makefile#L5-L6`

  ```text
  libtinyasr.dylib: $(SRC) $(HDR)
  $(CC) $(CFLAGS) -shared -fPIC -o $@ $(SRC) -lm
  ```

- Source: source code. Read: 2026-12-07. URL:
  `https://github.com/lokutor-ai/oido/blob/c8d60325ba8bffd4bad65a9ac63c713ee64d1aae/esp32/host/live_demo.py#L162-L163`

  ```text
  stream.feed(seg.buf[st["fed"]:have]); st["fed"] = have
  part = stream.partial()
  ```

### G5 — unclear

- not verified: fine-tuning THIS checkpoint with owner code: train/train_nemo_stream.py starts from
  NVIDIA's state_dict_plain.pt (--nemo) and its --init reads a training checkpoint, while only the
  quantized .tnm export is published (tnm_read.py dequantizes it only to verify the export and for
  parity checks); no owner code is shown training from the published .tnm. The entries below are
  context, not sufficient. Sources read:

- Source: source code. Read: 2026-12-07. URL:
  `https://github.com/lokutor-ai/oido/blob/c8d60325ba8bffd4bad65a9ac63c713ee64d1aae/train/train_nemo_stream.py#L21-L21`

  ```text
  Oido v2 architecture options (see nemo_small.py): --sub_ch 64 (light front end, channels kept by importance),
  ```

- Source: source code. Read: 2026-12-07. URL:
  `https://github.com/lokutor-ai/oido/blob/c8d60325ba8bffd4bad65a9ac63c713ee64d1aae/train/train_nemo_stream.py#L19-L19`

  ```text
  --bits 8/4 fake-quantize like train_nemo_qat.py.
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/lokutor-ai/oido/blob/c8d60325ba8bffd4bad65a9ac63c713ee64d1aae/train/train_nemo_stream.py#L223`

  ```text
      ap.add_argument("--nemo", required=True, help="dir with state_dict_plain.pt (+ tokenizer.model)")
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/lokutor-ai/oido/blob/c8d60325ba8bffd4bad65a9ac63c713ee64d1aae/train/train_nemo_stream.py#L235`

  ```text
      ap.add_argument("--init", default="", help="start from a checkpoint's (EMA) weights")
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/lokutor-ai/oido/blob/c8d60325ba8bffd4bad65a9ac63c713ee64d1aae/train/tnm_read.py#L3`

  ```text
  Used to verify the exported file against the training checkpoint and as the weight source of parity_v2.py --tnm.
  ```

### P1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/lokutor-ai/oido-v2-realtime-int4/blob/7cd4c5a5e942e691a572000b1952386c9fad5c80/README.md`

  ```text
  A streaming recognizer re-reads every weight for every chunk
  ```
