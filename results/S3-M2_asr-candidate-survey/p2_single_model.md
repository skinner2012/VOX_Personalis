# S3-M2 answer on a single model for [P2]

[P2] prefers one model that does recognition, polish ([R8]) and command understanding ([R13]). This
file covers every `summary.csv` row with `passes_r3 = yes`, native or not, with its `p1` shown.
For each, polish is `yes` when the publisher documents that the model itself rewrites recognized
speech into natural English as [R8] asks, and command is `yes` when the publisher documents that
the model itself takes a spoken command and corrects a word or span of text already shown. Sources
and quotes follow T3's evidence rules; read 2026-12-08.

Reading of `no` (author, 2026-12-08): the model's documented input and output count as evidence of
the negative. Command is `no` when the publisher documents audio-only input and a transcript as
output, so the model cannot receive the text already shown. Polish is `no` when the publisher
documents the output as a transcription of the speech; a card that says only "speech recognition"
leaves polish `unclear`.

## Overview

| model_id                                                      | p1      | polish  | command |
| ------------------------------------------------------------- | ------- | ------- | ------- |
| `nvidia/nemotron-speech-streaming-en-0.6b`                    | yes     | no      | no      |
| `UsefulSensors/moonshine-streaming-small`                     | no      | no      | no      |
| `UsefulSensors/moonshine-streaming-medium`                    | no      | no      | no      |
| `nvidia/stt_en_fastconformer_hybrid_large_streaming_multi`    | yes     | no      | no      |
| `nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc` | yes     | no      | no      |
| `nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms`    | yes     | no      | no      |
| `nvidia/multitalker-parakeet-streaming-0.6b-v1`               | yes     | no      | no      |
| `nvidia/nemotron-3.5-asr-streaming-0.6b`                      | yes     | no      | no      |
| `nvidia/parakeet_realtime_eou_120m-v1`                        | yes     | unclear | no      |
| `moonshine-ai/moonshine-streaming-tiny`                       | no      | no      | no      |
| `speechbrain/asr-streaming-conformer-librispeech`             | yes     | no      | no      |
| `speechbrain/asr-streaming-conformer-gigaspeech`              | yes     | no      | no      |
| `espnet/tedlium2_streaming_transformer`                       | unclear | unclear | no      |
| `qfuxa/qwen3-asr-0.6b-streaming`                              | no      | no      | unclear |
| `Steveeeeeeen/cohere-streaming`                               | no      | unclear | no      |

## Entries

### `nvidia/nemotron-speech-streaming-en-0.6b`

- Record: `candidates/nvidia-nemotron-speech-streaming-en.md`

- p1: yes

- polish: no. The card says the model transcribes speech to text; it documents no rewriting into
  written style.

- command: no. The card documents audio input and a text-transcript output, so the model cannot
  receive the already shown text to correct.

- Evidence for polish (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b/blob/ebe59e5a817142986528bbbee5dba8db7b38ed50/README.md#L192`

  ```text
  It transcribes speech into the English alphabet, spaces, and apostrophes, with full support for punctuation and capitalization. Trained on the ASRSet, a massive dataset of approximately 250,000 hours of US English (en-US) speech, it is engineered to perform across diverse and challenging acoustic conditions.
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b/blob/ebe59e5a817142986528bbbee5dba8db7b38ed50/README.md#L477-L479`

  ```text
  ### Input
   * Input Type(s): Audio <br>
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b/blob/ebe59e5a817142986528bbbee5dba8db7b38ed50/README.md#L487-L489`

  ```text
  ### Output
   * Output Type(s): Text String in English <br>
  ```

- Evidence for polish (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b/blob/ebe59e5a817142986528bbbee5dba8db7b38ed50/README.md#L192`

  ```text
  It transcribes speech into the English alphabet, spaces, and apostrophes, with full support for punctuation and capitalization. Trained on the ASRSet, a massive dataset of approximately 250,000 hours of US English (en-US) speech, it is engineered to perform across diverse and challenging acoustic conditions.
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b/blob/ebe59e5a817142986528bbbee5dba8db7b38ed50/README.md#L479`

  ```text
   * Input Type(s): Audio <br>
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b/blob/ebe59e5a817142986528bbbee5dba8db7b38ed50/README.md#L489`

  ```text
   * Output Type(s): Text String in English <br>
  ```

### `UsefulSensors/moonshine-streaming-small`

- Record: `candidates/moonshine-streaming-small.md`

- p1: no

- polish: no. The card states the intended use is on-device English speech transcription and gives
  no rewriting or filler removal; the card also lists 'voice commands' only as an application of
  transcription.

- command: no. The card's usage code feeds only audio samples to the processor and decodes the
  generated ids into a transcript, so no text already shown can be passed in.

- Evidence for polish (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/moonshine-ai/moonshine-streaming-small/blob/2c036506f23a09c18df5a50057599ba6d9280999/README.md`

  ```text
  These models are intended for low-latency, on-device English speech
  transcription on memory- and compute-constrained platforms (roughly
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/moonshine-ai/moonshine-streaming-small/blob/2c036506f23a09c18df5a50057599ba6d9280999/README.md`

  ```text
  print(processor.decode(generated_ids[0], skip_special_tokens=True))
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/moonshine-ai/moonshine-streaming-small/blob/2c036506f23a09c18df5a50057599ba6d9280999/README.md#L14`

  ```text
  pairs a lightweight 50~Hz audio frontend with a sliding-window Transformer
  encoder to deliver low-latency streaming ASR on edge-class hardware.
  ```

### `UsefulSensors/moonshine-streaming-medium`

- Record: `candidates/moonshine-streaming-medium.md`

- p1: no

- polish: no. The card states the intended use is on-device English speech transcription and gives
  no rewriting or filler removal; the card also lists 'voice commands' only as an application of
  transcription.

- command: no. The card's usage code feeds only audio samples to the processor and decodes the
  generated ids into a transcript, so no text already shown can be passed in.

- Evidence for polish (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/moonshine-ai/moonshine-streaming-medium/blob/57b843633a8c183cadf6699ffa761377a933a866/README.md`

  ```text
  These models are intended for low-latency, on-device English speech
  transcription on memory- and compute-constrained platforms (roughly
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/moonshine-ai/moonshine-streaming-medium/blob/57b843633a8c183cadf6699ffa761377a933a866/README.md`

  ```text
  print(processor.decode(generated_ids[0], skip_special_tokens=True))
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/moonshine-ai/moonshine-streaming-medium/blob/57b843633a8c183cadf6699ffa761377a933a866/README.md#L14`

  ```text
  pairs a lightweight 50~Hz audio frontend with a sliding-window Transformer
  encoder to deliver low-latency streaming ASR on edge-class hardware.
  ```

### `nvidia/stt_en_fastconformer_hybrid_large_streaming_multi`

- Record: `candidates/nvidia-stt-en-fastconformer-hybrid-large-streaming-multi.md`

- p1: yes

- polish: no. The card says the model transcribes speech to text; it documents no rewriting into
  written style.

- command: no. The card documents audio input and a text-transcript output, so the model cannot
  receive the already shown text to correct.

- Evidence for polish (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_large_streaming_multi/blob/ae98143333690bd7ced4bc8ec16769bcb8918374/README.md#L203`

  ```text
  This model provides transcribed speech as a string for a given audio sample.
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_large_streaming_multi/blob/ae98143333690bd7ced4bc8ec16769bcb8918374/README.md#L197-L199`

  ```text
  ### Input
  This model accepts 16000 KHz Mono-channel Audio (wav files) as input.
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_large_streaming_multi/blob/ae98143333690bd7ced4bc8ec16769bcb8918374/README.md#L201-L203`

  ```text
  ### Output
  This model provides transcribed speech as a string for a given audio sample.
  ```

- Evidence for polish (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_large_streaming_multi/blob/ae98143333690bd7ced4bc8ec16769bcb8918374/README.md#L203`

  ```text
  This model provides transcribed speech as a string for a given audio sample.
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_large_streaming_multi/blob/ae98143333690bd7ced4bc8ec16769bcb8918374/README.md#L199`

  ```text
  This model accepts 16000 KHz Mono-channel Audio (wav files) as input.
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_large_streaming_multi/blob/ae98143333690bd7ced4bc8ec16769bcb8918374/README.md#L203`

  ```text
  This model provides transcribed speech as a string for a given audio sample.
  ```

### `nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc`

- Record: `candidates/nvidia-stt-en-fastconformer-hybrid-medium-streaming-80ms-pc.md`

- p1: yes

- polish: no. The card says the model transcribes speech to text; it documents no rewriting into
  written style.

- command: no. The card documents audio input and a text-transcript output, so the model cannot
  receive the already shown text to correct.

- Evidence for polish (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc/blob/915199e407dab61188ead46b7d8fd05596ea77f1/README.md#L131`

  ```text
  This model provides transcribed speech as a string for a given audio sample.
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc/blob/915199e407dab61188ead46b7d8fd05596ea77f1/README.md#L124-L126`

  ```text
  ### Input
    - **Input Type:** Audio
    - **Input Format(s):** .wav files
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc/blob/915199e407dab61188ead46b7d8fd05596ea77f1/README.md#L129-L131`

  ```text
  ### Output
  This model provides transcribed speech as a string for a given audio sample.
  ```

- Evidence for polish (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc/blob/915199e407dab61188ead46b7d8fd05596ea77f1/README.md#L131`

  ```text
  This model provides transcribed speech as a string for a given audio sample.
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc/blob/915199e407dab61188ead46b7d8fd05596ea77f1/README.md#L125`

  ```text
    - **Input Type:** Audio
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc/blob/915199e407dab61188ead46b7d8fd05596ea77f1/README.md#L131`

  ```text
  This model provides transcribed speech as a string for a given audio sample.
  ```

### `nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms`

- Record: `candidates/nvidia-stt-en-fastconformer-hybrid-medium-streaming-80ms.md`

- p1: yes

- polish: no. The card says the model transcribes speech to text; it documents no rewriting into
  written style.

- command: no. The card documents audio input and a text-transcript output, so the model cannot
  receive the already shown text to correct.

- Evidence for polish (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms/blob/4207369a331fbeb613ec686cba970c2f76f8c30d/README.md#L132`

  ```text
  This model provides transcribed speech as a string for a given audio sample.
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms/blob/4207369a331fbeb613ec686cba970c2f76f8c30d/README.md#L125-L127`

  ```text
  ### Input
    - **Input Type:** Audio
    - **Input Format(s):** .wav files
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms/blob/4207369a331fbeb613ec686cba970c2f76f8c30d/README.md#L130-L132`

  ```text
  ### Output
  This model provides transcribed speech as a string for a given audio sample.
  ```

- Evidence for polish (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms/blob/4207369a331fbeb613ec686cba970c2f76f8c30d/README.md#L132`

  ```text
  This model provides transcribed speech as a string for a given audio sample.
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms/blob/4207369a331fbeb613ec686cba970c2f76f8c30d/README.md#L126`

  ```text
    - **Input Type:** Audio
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms/blob/4207369a331fbeb613ec686cba970c2f76f8c30d/README.md#L132`

  ```text
  This model provides transcribed speech as a string for a given audio sample.
  ```

### `nvidia/multitalker-parakeet-streaming-0.6b-v1`

- Record: `candidates/nvidia-multitalker-parakeet-streaming-0-6b-v1.md`

- p1: yes

- polish: no. The card documents transcription output (SegLST) and transcription training targets;
  no rewriting into written style.

- command: no. Input is mono audio (plus diarization outputs, not text) and output is a SegLST
  transcript, so no text-correction command.

- Evidence for polish (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/multitalker-parakeet-streaming-0.6b-v1/blob/8749fc71fd6e2d88ef230159bbf2aea69b524ee1/README.md#L384`

  ```text
  ## Datasets
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/multitalker-parakeet-streaming-0.6b-v1/blob/8749fc71fd6e2d88ef230159bbf2aea69b524ee1/README.md#L376-L378`

  ```text
  ### Input
  This model accepts single-channel (mono) audio sampled at 16,000 Hz.
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/multitalker-parakeet-streaming-0.6b-v1/blob/8749fc71fd6e2d88ef230159bbf2aea69b524ee1/README.md#L380-L382`

  ```text
  ### Output
  The results will be found in `output_path`, which is in the seglst format. For more information please refer to [SegLST](https://github.com/fgnt/meeteval?tab=readme-ov-file#segment-wise-long-form-speech-transcription-annotation-seglst) format.
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/multitalker-parakeet-streaming-0.6b-v1/blob/8749fc71fd6e2d88ef230159bbf2aea69b524ee1/README.md#L378`

  ```text
  This model accepts single-channel (mono) audio sampled at 16,000 Hz.
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/multitalker-parakeet-streaming-0.6b-v1/blob/8749fc71fd6e2d88ef230159bbf2aea69b524ee1/README.md#L382`

  ```text
  The results will be found in `output_path`, which is in the seglst format. For more information please refer to [SegLST](https://github.com/fgnt/meeteval?tab=readme-ov-file#segment-wise-long-form-speech-transcription-annotation-seglst) format.
  ```

- Evidence for polish (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/multitalker-parakeet-streaming-0.6b-v1/blob/8749fc71fd6e2d88ef230159bbf2aea69b524ee1/README.md#L252`

  ```text
  - Produces transcription output specific to its target speaker
  ```

### `nvidia/nemotron-3.5-asr-streaming-0.6b`

- Record: `candidates/nvidia-nemotron-3-5-asr-streaming-0-6b.md`

- p1: yes

- polish: no. The card says the model transcribes speech to text; it documents no rewriting into
  written style.

- command: no. Inputs are audio and a language-ID string (not shown text); output is a transcript,
  so no text-correction command.

- Evidence for polish (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b/blob/ea30d66debe3740a08b573244286791d423d6b3e/README.md#L236`

  ```text
  **Nemotron 3.5 ASR** is a multilingual, streaming Automatic Speech Recognition (ASR) model engineered to deliver high-quality multilingual transcription across both low-latency streaming and high-throughput batch workloads. Developed by NVIDIA, this 600M parameter model transcribes speech into text with native support for punctuation and capitalization, and offers runtime flexibility with configurable chunk sizes, including 80ms, 160ms, 320ms, 560ms, and 1120ms.
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b/blob/ea30d66debe3740a08b573244286791d423d6b3e/README.md#L564-L566`

  ```text
  ### Input(s): <br>
  **Input Type(s):** Audio, Lang ID <br>
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b/blob/ea30d66debe3740a08b573244286791d423d6b3e/README.md#L574-L576`

  ```text
  By leveraging NVIDIA’s hardware (e.g. GPU cores) and software frameworks (e.g., CUDA libraries), the model achieves faster training and inference times compared to CPU-only solutions. <br>
  ### Output
  ```

- Evidence for polish (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b/blob/ea30d66debe3740a08b573244286791d423d6b3e/README.md#L236`

  ```text
  **Nemotron 3.5 ASR** is a multilingual, streaming Automatic Speech Recognition (ASR) model engineered to deliver high-quality multilingual transcription across both low-latency streaming and high-throughput batch workloads. Developed by NVIDIA, this 600M parameter model transcribes speech into text with native support for punctuation and capitalization, and offers runtime flexibility with configurable chunk sizes, including 80ms, 160ms, 320ms, 560ms, and 1120ms.
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b/blob/ea30d66debe3740a08b573244286791d423d6b3e/README.md#L566`

  ```text
  **Input Type(s):** Audio, Lang ID <br>
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b/blob/ea30d66debe3740a08b573244286791d423d6b3e/README.md#L578`

  ```text
  **Output Type(s):** Text String in Input Language <br>
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b/blob/ea30d66debe3740a08b573244286791d423d6b3e/README.md#L296`

  ```text
  - **Language Encoding** expands a 128-dim one-hot language vector across the time axis → (K=128, T), broadcasting the language identity to every frame.
  ```

### `nvidia/parakeet_realtime_eou_120m-v1`

- Record: `candidates/nvidia-parakeet-realtime-eou-120m-v1.md`

- p1: yes

- polish: unclear. not verified: A publisher statement about the output form (verbatim transcript or
  rewrite); looked at the Description, Input/Output and Training Datasets sections of the pinned
  card.

- command: no. Input is audio only and output is text with an optional EOU token, so no
  text-correction command.

- Evidence for polish (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/blob/a7e2b4629593dce0ec19f600e00e9904353fda2d/README.md#L33`

  ```text
  Parakeet-Realtime-EOU-120m-v1 is a streaming speech recognition model that also performs end-of-utterance (EOU) detection. It achieves low latency (80ms~160 ms) and signals EOU by emitting an `<EOU>` token at the end of each utterance. The model supports only English and does not output punctuation or capitalization.
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/blob/a7e2b4629593dce0ec19f600e00e9904353fda2d/README.md#L70-L72`

  ```text
  ### Input: <br>
  **Input Type(s):** Audio <br>
  **Input Format:** Audio waveform <br>
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/blob/a7e2b4629593dce0ec19f600e00e9904353fda2d/README.md#L76-L78`

  ```text
  ### Output: <br>
  **Output Type(s):** Text with optional `<EOU>` token (e.g., "what is your name\<EOU\>") <br>
  **Output Format:** String <br>
  ```

- Evidence for polish (unclear). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/blob/a7e2b4629593dce0ec19f600e00e9904353fda2d/README.md#L33`

  ```text
  Parakeet-Realtime-EOU-120m-v1 is a streaming speech recognition model that also performs end-of-utterance (EOU) detection. It achieves low latency (80ms~160 ms) and signals EOU by emitting an `<EOU>` token at the end of each utterance. The model supports only English and does not output punctuation or capitalization.
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/blob/a7e2b4629593dce0ec19f600e00e9904353fda2d/README.md#L71`

  ```text
  **Input Type(s):** Audio <br>
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/blob/a7e2b4629593dce0ec19f600e00e9904353fda2d/README.md#L77`

  ```text
  **Output Type(s):** Text with optional `<EOU>` token (e.g., "what is your name\<EOU\>") <br>
  ```

### `moonshine-ai/moonshine-streaming-tiny`

- Record: `candidates/moonshine-streaming-tiny.md`

- p1: no

- polish: no. The card states the intended use is on-device English speech transcription and gives
  no rewriting or filler removal; the card also lists 'voice commands' only as an application of
  transcription.

- command: no. The card's usage code feeds only audio samples to the processor and decodes the
  generated ids into a transcript, so no text already shown can be passed in.

- Evidence for polish (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/moonshine-ai/moonshine-streaming-tiny/blob/f8e9dfd8c562c257c151a907b7b7f2fe8ff8511a/README.md`

  ```text
  These models are intended for low-latency, on-device English speech
  transcription on memory- and compute-constrained platforms (roughly
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/moonshine-ai/moonshine-streaming-tiny/blob/f8e9dfd8c562c257c151a907b7b7f2fe8ff8511a/README.md`

  ```text
  print(processor.decode(generated_ids[0], skip_special_tokens=True))
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/moonshine-ai/moonshine-streaming-tiny/blob/f8e9dfd8c562c257c151a907b7b7f2fe8ff8511a/README.md#L14`

  ```text
  pairs a lightweight 50~Hz audio frontend with a sliding-window Transformer
  encoder to deliver low-latency streaming ASR on edge-class hardware.
  ```

### `speechbrain/asr-streaming-conformer-librispeech`

- Record: `candidates/speechbrain-asr-streaming-conformer-librispeech.md`

- p1: yes

- polish: no. The card describes an end-to-end automatic speech recognition system used for
  transcription and states no rewriting of the output.

- command: no. The card's inference call takes only an audio file path and a chunk configuration,
  and the system is trained on audio recordings, so it has no text input.

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/speechbrain/asr-streaming-conformer-librispeech/blob/83bc491f4bf6d241cd707095ad6b06ce81cce9fe/README.md`

  ```text
  The system is trained with recordings sampled at 16kHz (single channel).
  ```

- Evidence for polish (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/speechbrain/asr-streaming-conformer-librispeech/blob/83bc491f4bf6d241cd707095ad6b06ce81cce9fe/README.md#L85`

  ```text
  The model was trained with support for different chunk sizes (and even full context), and so is suitable for various chunk sizes and offline transcription.
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/speechbrain/asr-streaming-conformer-librispeech/blob/83bc491f4bf6d241cd707095ad6b06ce81cce9fe/README.md#L88`

  ```text
  The code will automatically normalize your audio (i.e., resampling + mono channel selection) when calling `transcribe_file` if needed.
  ```

### `speechbrain/asr-streaming-conformer-gigaspeech`

- Record: `candidates/speechbrain-asr-streaming-conformer-gigaspeech.md`

- p1: yes

- polish: no. The card describes an end-to-end automatic speech recognition system used for
  transcription and states no rewriting of the output.

- command: no. The card's inference call takes only an audio file path and a chunk configuration,
  and the system is trained on audio recordings, so it has no text input.

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/speechbrain/asr-streaming-conformer-gigaspeech/blob/2fc0f93164a610745e2293bc52ac006cc4786947/README.md`

  ```text
  The system is trained with recordings sampled at 16kHz (single channel).
  ```

- Evidence for polish (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/speechbrain/asr-streaming-conformer-gigaspeech/blob/2fc0f93164a610745e2293bc52ac006cc4786947/README.md#L75`

  ```text
  The model was trained with support for different chunk sizes (and even full context), and so is suitable for various chunk sizes and offline transcription.
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/speechbrain/asr-streaming-conformer-gigaspeech/blob/2fc0f93164a610745e2293bc52ac006cc4786947/README.md#L78`

  ```text
  The code will automatically normalize your audio (i.e., resampling + mono channel selection) when calling `transcribe_file` if needed.
  ```

### `espnet/tedlium2_streaming_transformer`

- Record: `candidates/espnet-tedlium2-streaming-transformer.md`

- p1: unclear

- polish: unclear. not verified: A publisher statement of the output's form (verbatim transcript or
  rewritten text); looked at the pinned card README.md only, which shows only 'results[0][0]'
  printed.

- command: no. The card's usage code passes only a 16 kHz audio array to the streaming recognizer
  and prints the hypothesis, so it has no text input.

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/espnet/tedlium2_streaming_transformer/blob/c67456173458a6d88a8c824c8c14f216320c5988/README.md`

  ```text
      results = s2t(speech=speech[i * chunk : (i + 1) * chunk], is_final=False)
  ```

- Evidence for command (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/espnet/tedlium2_streaming_transformer/blob/c67456173458a6d88a8c824c8c14f216320c5988/README.md#L45`

  ```text
  speech, rate = sf.read("audio.wav", dtype="float32")  # 16 kHz, one channel
  ```

### `qfuxa/qwen3-asr-0.6b-streaming`

- Record: `candidates/qfuxa-qwen3-asr-0-6b-streaming.md`

- p1: no

- polish: no. The publisher (qfuxa) documents a transcribe command and scores a settled transcript
  against human references with WER, and says nothing about rewriting; the Qwen3-ASR-0.6B base card
  likewise claims only transcription, so Qwen claims nothing more here.

- command: unclear. not verified: A publisher statement or test showing the model corrects earlier
  text from a spoken command; looked at the pinned card README, the repo README, and
  src/qwen3_asr_causal/streamer.py.

- Evidence for polish (no). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/qfuxa/qwen3-asr-0.6b-streaming/blob/827e7ae1d4212cf3080440da728b4d063fd2eef1/README.md`

  ```text
  qwen3-asr-causal transcribe audio.wav --backend hf --language en
  ```

- Evidence for command (unclear). Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/QuentinFuxa/Qwen3-ASR-causal/blob/89752586ca978d72773732422b81bf03eea2e5e2/src/qwen3_asr_causal/streamer.py#L63`

  ```text
  f"<|im_start|>system\n{context or ''}<|im_end|>\n"
  ```

- Evidence for command (unclear). Source: source code (publisher). Read: 2026-12-08. URL:
  `https://github.com/QuentinFuxa/Qwen3-ASR-causal/blob/89752586ca978d72773732422b81bf03eea2e5e2/src/qwen3_asr_causal/streamer.py#L544`

  ```text
  segment_prompt_context_prefix: str = "Previous transcript context:"
  ```

### `Steveeeeeeen/cohere-streaming`

- Record: `candidates/steveeeeeeen-cohere-streaming.md`

- p1: no

- polish: unclear. not verified: A publisher statement of what the light editing covers (filler
  removal, grammar, written style); looked at the pinned card README.md and the base model
  CohereLabs/cohere-transcribe-03-2026 README, which was empty when fetched (gated).

- command: no. The card's usage loop feeds only 16 kHz mono audio chunks to step() and gets a
  partial transcript back, so it has no text input.

- Evidence for polish (unclear). Source: model card (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/Steveeeeeeen/cohere-streaming/blob/ffceb4a0106d9038ee12dcf3bd6ec1b404e344ee/README.md`

  ```text
  - **Transcription style follows Cohere's:** lightly edited, not verbatim. This costs WER on verbatim references
  ```

- Evidence for command (no). Source: source code (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/Steveeeeeeen/cohere-streaming/blob/ffceb4a0106d9038ee12dcf3bd6ec1b404e344ee/model.py#L767`

  ```text
  def reset(self, language: str = "en") -> None:
  ```

- Evidence for command (no). Source: source code (publisher). Read: 2026-12-08. URL:
  `https://huggingface.co/Steveeeeeeen/cohere-streaming/blob/ffceb4a0106d9038ee12dcf3bd6ec1b404e344ee/model.py#L870`

  ```text
  def step(self, audio: np.ndarray) -> str:
  ```

## Answer

S3-M2 answer: no

S3-M8 gives the final answer to Open Question 4 of the spec; this is S3-M2's answer on its own
evidence.
