# espnet-tedlium2-streaming-transformer

- Checkpoints: `espnet/tedlium2_streaming_transformer`
- Publisher: ESPnet
- Family: ESPnet contextual-block streaming Transformer (hybrid CTC/attention)
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value   | Note                                                                                                                                                                                                                                                                                                                |
| -------------------------- | ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G1 publicly available      | yes     | not gated; weights in repo                                                                                                                                                                                                                                                                                          |
| G2 license                 | yes     | CC BY 4.0 (Creative Commons Attribution 4.0 International), stated on the espnet re-upload card alone: the original D-Keqi repo has no README, no LICENSE file and no license tag                                                                                                                                   |
| G3 streaming               | yes     | block-wise streaming Transformer                                                                                                                                                                                                                                                                                    |
| G4 local streaming runtime | yes     | ESPnet Speech2TextStreaming, plain PyTorch on CPU (the card runs device="cpu"); ESPnet documents macOS only as "installation only", so streaming inference on macOS rests on the plain PyTorch CPU code, which the G4 rule accepts                                                                                  |
| G5 fine-tuning path        | yes     | ESPnet recipe + streaming config; the recipe trains from scratch (init_param: []) in the same contextual-block streaming configuration, which counts as yes under the author's decision of 2026-12-07                                                                                                               |
| P1 native streaming        | unclear | not verified: the encoder re-feeds a fixed block overlap at constant cost, but each block's redone decoder step decodes over the whole buffer (cost grows with the utterance), and with beam_size 20 the shown interim hypothesis can change tokens older than the newest; the author ruled `unclear` on 2026-12-07 |

Commercial and redistribution terms: CC BY 4.0 permits commercial use, sharing and adapted
material, with attribution and a statement of changes.

## Notes

- Re-upload: the card says the model was trained and first published by Keqi Deng
  (`D-Keqi/espnet_asr_train_asr_streaming_transformer_raw_en_bpe500_sp_valid.acc.ave`) and that
  the weights are the same. The license is the one on the espnet card; the original repo (revision
  948310c11d224280984270ae4a3e9792b2fbffce) carries no README, no LICENSE file and no license tag
  in its API metadata, so the CC BY 4.0 verdict rests on the re-upload card alone.
- G2: Creative Commons Attribution 4.0 International (CC BY 4.0), declared on the espnet card.
  Training-data (TED-LIUM 2) terms were not assessed.
- G4: ESPnet's own `Speech2TextStreaming` is plain PyTorch and the card runs it with
  `device="cpu"`. ESPnet's installation doc lists MacOS12 as "installation only", but the CI
  workflow `ci_on_macos.yml` job `check_installable_on_macos` runs on `macOS-latest`, which is the
  stronger macOS citation; installation.md L31 describes CI coverage, not an inference limit. No
  ESPnet page names Apple Silicon, so macOS streaming inference rests on the plain PyTorch CPU
  code.
- G5: the card names the ESPnet recipe `egs2/tedlium2/asr1` and the config
  `conf/train_asr_streaming_transformer.yaml`, which sets the contextual block encoder that the
  streaming code asserts. ESPnet is the owner of the recipe; the recipe trains from scratch
  (`init_param: []` in the stored config).
- P1: the encoder processes contextual blocks (size 40, hop 16, look-ahead 16) with carried states
  and the beam search is blockwise-synchronous and online, so output is emitted as blocks arrive;
  overlapping frames sit inside the encoder's block design: forward_infer re-feeds the 24
  overlapping frames (block_size 40 - hop_size 16) of each block at constant cost and writes only
  hop_size output frames per block (`chunk_length = self.hop_size`), so the encoder emits each
  output frame once. `BatchBeamSearchOnline` returns interim hypotheses that include the newest
  token, then rolls back one step (`self.running_hyps = self.prev_hyps`, `self.process_idx -= 1`),
  so that token is decoded again with the next block and may change; with beam_size 20 the top
  hypothesis can also switch.
- P1 audit (2026-12-07): each redone step decodes over the whole buffer
  (`h = x.narrow(0, 0, cur_end_frame)`, L307; `incremental_decode` defaults to False, L39), so its
  cost grows with the
  utterance, and with the card's beam_size 20 the top interim hypothesis can change tokens older
  than the newest. The author's earlier `yes` (2026-12-07) assumed a one-token rollback at constant
  cost; with that premise not met, the author ruled `unclear` (not verified) the same day.
- G4 note: the decoder attends over a growing encoder buffer (`encbuffer`, L174), so per-token cost
  grows with utterance length. This is a note, not a verdict change.

## Evidence

### G1 — yes

- Source: model card metadata (publisher), HF API. Read: 2026-12-07. URL:
  `https://huggingface.co/api/models/espnet/tedlium2_streaming_transformer/revision/c67456173458a6d88a8c824c8c14f216320c5988`

  ```text
  "gated":false
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/espnet/tedlium2_streaming_transformer/blob/c67456173458a6d88a8c824c8c14f216320c5988/README.md`

  ```text
  s2t = Speech2TextStreaming.from_pretrained(
  "espnet/tedlium2_streaming_transformer",
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/espnet/tedlium2_streaming_transformer/blob/c67456173458a6d88a8c824c8c14f216320c5988/README.md`

  ```text
  license: cc-by-4.0
  ```

- Source: license text (publisher). Read: 2026-12-07. URL:
  `https://creativecommons.org/licenses/by/4.0/legalcode.en`

  ```text
  the Licensor hereby grants You a worldwide, royalty-free,
  non-sublicensable, non-exclusive, irrevocable license to
  exercise the Licensed Rights in the Licensed Material to:
  ```

- Source: license text (publisher). Read: 2026-12-07. URL:
  `https://creativecommons.org/licenses/by/4.0/legalcode.en`

  ```text
  reproduce and Share the Licensed Material, in whole or in
  part; and
  produce, reproduce, and Share Adapted Material.
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/espnet/tedlium2_streaming_transformer/blob/c67456173458a6d88a8c824c8c14f216320c5988/README.md`

  ```text
  A streaming Transformer: it decodes while the audio is still arriving, a block
  at a time, rather than waiting for the end of the utterance. Trained on
  ```

### G4 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/espnet/tedlium2_streaming_transformer/blob/c67456173458a6d88a8c824c8c14f216320c5988/README.md`

  ```text
  device="cpu",
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/espnet/espnet/blob/8ae64002a8c6f71de3c86488a1d4c369b27b30b1/espnet2/bin/asr_inference_streaming.py#L94-L96`

  ```text
  asr_model, asr_train_args = ASRTask.build_model_from_file(
  asr_train_config, asr_model_file, device
  )
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/espnet/espnet/blob/8ae64002a8c6f71de3c86488a1d4c369b27b30b1/espnet2/bin/asr_inference_streaming.py#L339-L339`

  ```text
  enc, _, self.encoder_states = self.asr_model.encoder(
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/espnet/espnet/blob/8ae64002a8c6f71de3c86488a1d4c369b27b30b1/espnet2/bin/asr_inference_streaming.py#L346-L347`

  ```text
  nbest_hyps = self.beam_search(
  x=enc[0],
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/espnet/espnet/blob/8ae64002a8c6f71de3c86488a1d4c369b27b30b1/espnet2/bin/asr_inference_streaming.py#L452-L452`

  ```text
  device = "cpu"
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/espnet/espnet/blob/8ae64002a8c6f71de3c86488a1d4c369b27b30b1/doc/installation.md#L38`

  ```text
  - MacOS12 (installation only)
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/espnet/espnet/blob/8ae64002a8c6f71de3c86488a1d4c369b27b30b1/.github/workflows/ci_on_macos.yml#L60-L61`

  ```text
    check_installable_on_macos:
      runs-on: macOS-latest
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/espnet/espnet/blob/8ae64002a8c6f71de3c86488a1d4c369b27b30b1/doc/installation.md#L31-L31`

  ```text
  We support the following Linux distributions with CI.
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/espnet/espnet/blob/8ae64002a8c6f71de3c86488a1d4c369b27b30b1/espnet2/legacy/nets/batch_beam_search_online.py#L174-L174`

  ```text
              self.encbuffer = torch.cat([self.encbuffer, x], axis=0)
  ```

### G5 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/espnet/tedlium2_streaming_transformer/blob/c67456173458a6d88a8c824c8c14f216320c5988/README.md`

  ```text
  TED-LIUM 2 with the `egs2/tedlium2/asr1` recipe and
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/espnet/espnet/blob/8ae64002a8c6f71de3c86488a1d4c369b27b30b1/egs2/tedlium2/asr1/conf/train_asr_streaming_transformer.yaml#L14-L16`

  ```text
  block_size: 40
  hop_size: 16
  look_ahead: 16
  ```

- Source: training config stored with the weights (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/espnet/tedlium2_streaming_transformer/blob/c67456173458a6d88a8c824c8c14f216320c5988/exp/asr_train_asr_streaming_transformer_raw_en_bpe500_sp/config.yaml`

  ```text
  config: conf/train_asr_streaming_transformer.yaml
  ```

### P1 — unclear

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/espnet/espnet/blob/8ae64002a8c6f71de3c86488a1d4c369b27b30b1/espnet2/bin/asr_inference_streaming.py#L41-L41`

  ```text
  Details in "Streaming Transformer ASR with Blockwise Synchronous Beam Search"
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/espnet/espnet/blob/8ae64002a8c6f71de3c86488a1d4c369b27b30b1/espnet2/bin/asr_inference_streaming.py#L339-L341`

  ```text
  enc, _, self.encoder_states = self.asr_model.encoder(
  feats,
  feats_lengths,
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/espnet/espnet/blob/8ae64002a8c6f71de3c86488a1d4c369b27b30b1/espnet2/asr/encoder/contextual_block_transformer_encoder.py#L481-L482`

  ```text
              overlap_size = self.block_size - self.hop_size
              block_num = max(0, xs_pad.size(1) - overlap_size) // self.hop_size
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/espnet/espnet/blob/8ae64002a8c6f71de3c86488a1d4c369b27b30b1/espnet2/asr/encoder/contextual_block_transformer_encoder.py#L571-L573`

  ```text
                  chunk_length = self.hop_size
              ys_pad[:, cur_hop : cur_hop + chunk_length] = ys_chunk[
                  :, i, offset : offset + chunk_length
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/espnet/espnet/blob/8ae64002a8c6f71de3c86488a1d4c369b27b30b1/espnet2/legacy/nets/batch_beam_search_online.py#L464-L464`

  ```text
              rets = self.assemble_hyps(local_ended_hyps)
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/espnet/espnet/blob/8ae64002a8c6f71de3c86488a1d4c369b27b30b1/espnet2/legacy/nets/batch_beam_search_online.py#L466-L468`

  ```text
              if self.process_idx > 1 and len(self.prev_hyps) > 0:
                  self.running_hyps = self.prev_hyps
                  self.process_idx -= 1
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/espnet/espnet/blob/8ae64002a8c6f71de3c86488a1d4c369b27b30b1/espnet2/legacy/nets/batch_beam_search_online.py#L307-L307`

  ```text
                      h = x.narrow(0, 0, cur_end_frame)
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/espnet/espnet/blob/8ae64002a8c6f71de3c86488a1d4c369b27b30b1/espnet2/legacy/nets/batch_beam_search_online.py#L39-L39`

  ```text
          incremental_decode=False,
  ```
