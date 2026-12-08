# kyutai-stt-2-6b-en

- Checkpoints: `kyutai/stt-2.6b-en`
- Publisher: Kyutai
- Family: Kyutai Delayed Streams Modeling (STT)
- Date checked: 2026-12-07

## Verdicts

| Verdict                    | Value | Note                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| -------------------------- | ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G1 publicly available      | yes   | weights on Hugging Face, not gated (HF API gated=false); the publisher README downloads them by repo id                                                                                                                                                                                                                                                                                                                                                                                                                               |
| G2 license                 | yes   | Creative Commons Attribution 4.0 International (CC-BY-4.0); card: "Model weights are licensed under CC-BY 4.0"                                                                                                                                                                                                                                                                                                                                                                                                                        |
| G3 streaming               | yes   | streaming speech-to-text by design (card)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| G4 local streaming runtime | yes   | publisher MLX code (moshi_mlx run_inference and the stt_from_mic_mlx.py script) runs on Apple silicon and encodes and decodes in 1920-sample (12.5 Hz frame) steps, each step feeding gen.step; the README streams kyutai/stt-2.6b-en-mlx, a separate MLX-layout repo whose card is this model's card (its model.safetensors differs in size from this checkpoint's, so a fine-tuned checkpoint would need conversion, not verified); the mic script defaults to stt-1b-en_fr-mlx and loads weights from the repo passed by --hf-repo |
| G5 fine-tuning path        | no    | the owner FAQ says its finetuning code (moshi-finetune) "has not been adapted to the Speech-To-Text and Text-To-Speech models yet", so no owner code is shown training this model; the README checks (moshi-finetune README at 2acc879fe7c48f885a18f6cc9548bccb2674d87b) found nothing contrary                                                                                                                                                                                                                                       |
| P1 native streaming        | yes   | the model emits one text token per 12.5 Hz audio frame as audio arrives (step per frame); no re-decoding in the shown code; run_inference steps 1920 audio samples per text token                                                                                                                                                                                                                                                                                                                                                     |

Commercial and redistribution terms: CC BY 4.0 permits commercial use, adaptation and
redistribution if attribution is given, a license link is included and changes are indicated.

## Evidence

### G1 — yes

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/kyutai-labs/delayed-streams-modeling/blob/4c4f65e147df056adf3346290d64c7b9649b18c9/README.md#L70`

  ```text
  python -m moshi.run_inference --hf-repo kyutai/stt-2.6b-en audio/bria.mp3
  ```

### G2 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/kyutai/stt-2.6b-en/blob/a07aec56d22be5589cd0bc8709c75b6cf3e3039d/README.md`

  ```text
  license: cc-by-4.0
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/kyutai/stt-2.6b-en/blob/a07aec56d22be5589cd0bc8709c75b6cf3e3039d/README.md`

  ```text
  * License: Model weights are licensed under CC-BY 4.0
  ```

### G3 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/kyutai/stt-2.6b-en/blob/a07aec56d22be5589cd0bc8709c75b6cf3e3039d/README.md`

  ```text
  Unlike offline speech-to-text, where the model needs the entire audio to produce the transcript,
  our model starts to output the transcript as soon as a few seconds of audio become available.
  ```

### G4 — yes

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/kyutai-labs/delayed-streams-modeling/blob/4c4f65e147df056adf3346290d64c7b9649b18c9/README.md#L178-L179`

  ```text
  hardware acceleration on Apple silicon.
  ```

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/kyutai-labs/delayed-streams-modeling/blob/4c4f65e147df056adf3346290d64c7b9649b18c9/README.md#L187`

  ```text
  python -m moshi_mlx.run_inference --hf-repo kyutai/stt-2.6b-en-mlx audio/bria.mp3 --temp 0
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/kyutai-labs/delayed-streams-modeling/blob/4c4f65e147df056adf3346290d64c7b9649b18c9/scripts/stt_from_mic_mlx.py#L96`

  ```text
              other_audio_tokens = audio_tokenizer.encode_step(block[None, 0:1])
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/kyutai-labs/delayed-streams-modeling/blob/4c4f65e147df056adf3346290d64c7b9649b18c9/scripts/stt_from_mic_mlx.py#L107-L108`

  ```text
              else:
                  text_token = gen.step(other_audio_tokens[0])
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/kyutai-labs/delayed-streams-modeling/blob/4c4f65e147df056adf3346290d64c7b9649b18c9/scripts/stt_from_mic_mlx.py#L38`

  ```text
              args.hf_repo = "kyutai/stt-1b-en_fr-mlx"
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/kyutai-labs/delayed-streams-modeling/blob/4c4f65e147df056adf3346290d64c7b9649b18c9/scripts/stt_from_mic_mlx.py#L59`

  ```text
          model.load_weights(moshi_weights, strict=True)
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/kyutai-labs/moshi/blob/e6a55d2722a65870ef52a6c9f6ecfc0e90f38362/moshi_mlx/moshi_mlx/run_inference.py#L142-L143`

  ```text
          pcm_data = in_pcms[:, idx * 1920 : (idx + 1) * 1920]
          other_audio_tokens = audio_tokenizer.encode_step(pcm_data[None, 0:1])
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/kyutai-labs/moshi/blob/e6a55d2722a65870ef52a6c9f6ecfc0e90f38362/moshi_mlx/moshi_mlx/run_inference.py#L147`

  ```text
          text_token = gen.step(other_audio_tokens[0], ct)
  ```

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/kyutai/stt-2.6b-en-mlx/blob/5ccfc8f844ab8abaf591c7954f70c07e72325554/README.md`

  ```text
  - `kyutai/stt-2.6b-en`, an English-only model with ~2.6B parameters and a 2.5 second delay.
  ```

### G5 — no

- Source: official documentation (publisher). Read: 2026-12-07. URL:
  `https://github.com/kyutai-labs/delayed-streams-modeling/blob/4c4f65e147df056adf3346290d64c7b9649b18c9/FAQ.md#L52-L54`

  ```text
  This code has not been adapted to the Speech-To-Text and Text-To-Speech models
  yet, but it should be a good starting point.
  ```

### P1 — yes

- Source: model card (publisher). Read: 2026-12-07. URL:
  `https://huggingface.co/kyutai/stt-2.6b-en/blob/a07aec56d22be5589cd0bc8709c75b6cf3e3039d/README.md`

  ```text
  Kyutai STT is a decoder-only model for streaming speech-to-text.
  ```

- Source: source code (publisher). Read: 2026-12-07. URL:
  `https://github.com/kyutai-labs/delayed-streams-modeling/blob/4c4f65e147df056adf3346290d64c7b9649b18c9/scripts/stt_from_mic_mlx.py#L107-L108`

  ```text
              else:
                  text_token = gen.step(other_audio_tokens[0])
  ```
