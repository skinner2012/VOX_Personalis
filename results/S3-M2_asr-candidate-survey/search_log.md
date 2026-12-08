# S3-M2 search log

Desk research for T1 of `docs/tasks/S3-M2-asr-candidate-survey.md`. One entry per search made or
list read. `Models added` lists the `longlist.csv` rows whose `found_via` names the entry;
`Also found` lists models the entry found that an earlier seed or entry had already added.

## Notes

- `UsefulSensors/moonshine-streaming-small` and `UsefulSensors/moonshine-streaming-medium` (the
  seed ids) redirect on Hugging Face to `moonshine-ai/moonshine-streaming-small` and
  `moonshine-ai/moonshine-streaming-medium` (HTTP 307, checked 2026-12-07). `longlist.csv` keeps
  the seed ids that T1's Acceptance names; their `streaming_claim_url` is the `moonshine-ai` page.
- A copy of a checkpoint's weights converted to another format (ONNX, int8, MLX, CoreML, LiteRT)
  gets no row of its own; it is listed under Conversions below with the row it copies.
- Seeds whose model was also found by a search keep the seed as `found_via`.
- For icefall checkpoints, the recipe's `RESULTS.md` in `k2-fsa/icefall`, written by the toolkit's
  owner and linking the checkpoint, counts as the publisher's statement that it streams.
- `VISAI-AI/visai-openspeech-streaming-flash-preview` is gated (manual approval); its card could
  not be read, so its streaming claim is the publisher's paper.
- Every icefall streaming transducer has `dead_end` 1, Zipformer or not: they share the dead end's
  training toolkit, and the author rules in T2 whether that is a reopening.

## First round

### nemo-01

- Date: 2026-12-07
- Source: NVIDIA NeMo docs, ASR All Checkpoints
- Query or list:
  `https://docs.nvidia.com/nemo-framework/user-guide/latest/nemotoolkit/asr/all_chkpt.html`
- Results looked at: 105
- Models added: none
- Also found: `nvidia/stt_en_fastconformer_hybrid_large_streaming_multi`,
  `nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms`,
  `nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc`,
  `nvidia/multitalker-parakeet-streaming-0.6b-v1`
- Notes: Read whole list (105 model names). English streaming entries: the 3 FastConformer hybrid
  streaming + multitalker. Excluded stt_ka\_...\_streaming_80ms_pc (Georgian). The list does not
  name nemotron-speech-streaming-en or later models (stale vs HF). Rows filed under the NeMo seed.

### nemo-02

- Date: 2026-12-07
- Source: NVIDIA NeMo docs, ASR Models page
- Query or list:
  `https://docs.nvidia.com/nemo-framework/user-guide/latest/nemotoolkit/asr/models.html`
- Results looked at: 1
- Models added: none
- Notes: Cache-aware Streaming Conformer section and Multitalker Cache-aware Streaming FastConformer
  section; confirms the same checkpoints, no new English ids.

### nemo-03

- Date: 2026-12-07
- Source: Hugging Face API, nvidia org ASR list
- Query or list:
  `https://huggingface.co/api/models?author=nvidia&pipeline_tag=automatic-speech-recognition&limit=500`
- Results looked at: 94
- Models added: `nvidia/nemotron-3.5-asr-streaming-0.6b`, `nvidia/parakeet-unified-en-0.6b`,
  `nvidia/nemotron-labs-unified-asr-0.6b`
- Notes: Read all 94 model cards (README raw), grepped for
  streaming/cache-aware/real-time/low-latency. Excluded: diar_streaming_sortformer (diarization),
  stt_ka\_\* (Georgian), Nemotron-3.5-Transcribe-30B family (card says offline), Riva marketing
  lines on older offline cards, parakeet-tdt-0.6b-v3 (see borderline). Seeds and NeMo-list ids
  already found not re-added.

### nemo-04

- Date: 2026-12-07
- Source: Hugging Face model cards and GitHub (seed evidence)
- Query or list:
  HF cards of the 2 Moonshine and 2 Zipformer seed ids; `github.com/moonshine-ai/moonshine` README;
  `k2-fsa/icefall` PRs 984, 1058 and `egs/librispeech/ASR/RESULTS.md` at 6e15e85
- Results looked at: 7
- Models added: none
- Notes: UsefulSensors/moonshine-streaming-\* redirect (HTTP 307) to
  moonshine-ai/moonshine-streaming-\*; rows use the moonshine-ai id. Not a search; evidence reading
  for seed rows.

### hf-01

- Date: 2026-12-07
- Source: Hugging Face Hub API (models search)
- Query or list:
  `https://huggingface.co/api/models?pipeline_tag=automatic-speech-recognition&language=en&search=streaming&limit=1000&sort=downloads`
- Results looked at: 536
- Models added: `Akshatkasera007/STT-streaming-zipformer-indian-en`, `GilgameshWind/X-ASR-zh-en`,
  `Luigi/x-asr-zh-en-streaming-ntuml2021-ft-demo`, `MLSpeech/WhisperRT-Streaming`,
  `Steveeeeeeen/cohere-streaming`, `espnet/tedlium2_streaming_transformer`,
  `lelegu/omni-router-speechcrawl-streaming-asr-0.6b-v1`, `lmcu000/zipformer-streaming-zh-en-vi-v4`,
  `lowdown-labs/fela-streaming-asr`, `microsoft/VibeVoice-ASR-Streaming-1.5B`,
  `microsoft/VibeVoice-ASR-Streaming-7B`, `moonshine-ai/moonshine-streaming-tiny`,
  `qfuxa/qwen3-asr-0.6b-streaming`, `speechbrain/asr-streaming-conformer-gigaspeech`,
  `speechbrain/asr-streaming-conformer-librispeech`,
  `vanshnawander/sapc2-streaming-fastconformer-114m`,
  `vanshnawander/sapc2-streaming-fastconformer-114m-accurate`
- Also found: `UsefulSensors/moonshine-streaming-medium`, `UsefulSensors/moonshine-streaming-small`,
  `nvidia/multitalker-parakeet-streaming-0.6b-v1`, `nvidia/nemotron-3.5-asr-streaming-0.6b`,
  `nvidia/nemotron-speech-streaming-en-0.6b`,
  `nvidia/stt_en_fastconformer_hybrid_large_streaming_multi`,
  `nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms`,
  `nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc`
- Notes: The language=en parameter appears to have no effect: the unfiltered query returned the same
  list. Read top-200 by downloads by name; read cards of every English-capable non-copy candidate
  (incl. hits ranked 200-536 picked by name: speechbrain, espnet, vibevoice mirrors, nvidia multi,
  etc.). Roughly 330 hits were screened by name only (multilingual/non-English fine-tunes,
  GGUF/ONNX/CoreML/MLX copies, diarization). No Whisper-derived streaming fine-tune other than
  WhisperRT-Streaming qualified.

### hf-02

- Date: 2026-12-07
- Source: Hugging Face Hub API (models search)
- Query or list:
  `https://huggingface.co/api/models?pipeline_tag=automatic-speech-recognition&search=streaming&limit=1000&sort=downloads`
- Results looked at: 536
- Models added: none
- Notes: No language filter. Result list identical to the language=en entry (the language parameter
  did not change the hit list). Read top-200 by downloads by name; read cards of every
  English-capable non-copy candidate (incl. hits ranked 200-536 picked by name: speechbrain, espnet,
  vibevoice mirrors, nvidia multi, etc.). Roughly 330 hits were screened by name only
  (multilingual/non-English fine-tunes, GGUF/ONNX/CoreML/MLX copies, diarization). No
  Whisper-derived streaming fine-tune other than WhisperRT-Streaming qualified.

### hf-03

- Date: 2026-12-07
- Source: Hugging Face Hub API (models search)
- Query or list:
  `https://huggingface.co/api/models?pipeline_tag=automatic-speech-recognition&language=en&search=cache-aware&limit=1000&sort=downloads`
- Results looked at: 2
- Models added: none
- Notes: The language=en parameter appears to have no effect: the unfiltered query returned the same
  list. Both hits are pltobing ONNX exports; cards gated/unreadable (borderline).

### hf-04

- Date: 2026-12-07
- Source: Hugging Face Hub API (models search)
- Query or list:
  `https://huggingface.co/api/models?pipeline_tag=automatic-speech-recognition&search=cache-aware&limit=1000&sort=downloads`
- Results looked at: 2
- Models added: none
- Notes: No language filter. Result list identical to the language=en entry (the language parameter
  did not change the hit list). Both hits are pltobing ONNX exports; cards gated/unreadable
  (borderline).

### hf-05

- Date: 2026-12-07
- Source: Hugging Face Hub API (models search)
- Query or list:
  `https://huggingface.co/api/models?pipeline_tag=automatic-speech-recognition&language=en&search=online&limit=1000&sort=downloads`
- Results looked at: 3
- Models added: none
- Notes: The language=en parameter appears to have no effect: the unfiltered query returned the same
  list. 3 hits: Chinese/Cantonese paraformer online variants (zh, not English); excluded.

### hf-06

- Date: 2026-12-07
- Source: Hugging Face Hub API (models search)
- Query or list:
  `https://huggingface.co/api/models?pipeline_tag=automatic-speech-recognition&search=online&limit=1000&sort=downloads`
- Results looked at: 3
- Models added: none
- Notes: No language filter. Result list identical to the language=en entry (the language parameter
  did not change the hit list). 3 hits: Chinese/Cantonese paraformer online variants (zh, not
  English); excluded.

### hf-07

- Date: 2026-12-07
- Source: Hugging Face Hub API (models search)
- Query or list:
  `https://huggingface.co/api/models?pipeline_tag=automatic-speech-recognition&language=en&search=real-time&limit=1000&sort=downloads`
- Results looked at: 102
- Models added: `mistralai/Voxtral-Mini-4B-Realtime-2602`, `nvidia/parakeet_realtime_eou_120m-v1`
- Notes: The language=en parameter appears to have no effect: the unfiltered query returned the same
  list. 102 hits, all cards screened by name: Voxtral Realtime and its quantized copies
  (conversions), parakeet-realtime-eou copies, Thai typhoon realtime, shona fine-tunes. Parakeet EOU
  original found by following the FluidInference card link.

### hf-08

- Date: 2026-12-07
- Source: Hugging Face Hub API (models search)
- Query or list:
  `https://huggingface.co/api/models?pipeline_tag=automatic-speech-recognition&search=real-time&limit=1000&sort=downloads`
- Results looked at: 102
- Models added: none
- Notes: No language filter. Result list identical to the language=en entry (the language parameter
  did not change the hit list). 102 hits, all cards screened by name: Voxtral Realtime and its
  quantized copies (conversions), parakeet-realtime-eou copies, Thai typhoon realtime, shona
  fine-tunes. Parakeet EOU original found by following the FluidInference card link.

### hf-09

- Date: 2026-12-07
- Source: Hugging Face Hub API (models search)
- Query or list:
  `https://huggingface.co/api/models?pipeline_tag=automatic-speech-recognition&language=en&search=chunk&limit=1000&sort=downloads`
- Results looked at: 48
- Models added: none
- Notes: The language=en parameter appears to have no effect: the unfiltered query returned the same
  list. 48 hits: ChunkFormer (long-form chunking, not streaming claim), dys-asr Parakeet
  chunk-cutout (training-data augmentation, not streaming), Whisper chunk fine-tunes; none added.

### hf-10

- Date: 2026-12-07
- Source: Hugging Face Hub API (models search)
- Query or list:
  `https://huggingface.co/api/models?pipeline_tag=automatic-speech-recognition&search=chunk&limit=1000&sort=downloads`
- Results looked at: 48
- Models added: none
- Notes: No language filter. Result list identical to the language=en entry (the language parameter
  did not change the hit list). 48 hits: ChunkFormer (long-form chunking, not streaming claim),
  dys-asr Parakeet chunk-cutout (training-data augmentation, not streaming), Whisper chunk
  fine-tunes; none added.

### hf-11

- Date: 2026-12-07
- Source: Hugging Face Hub API (models search)
- Query or list:
  `https://huggingface.co/api/models?pipeline_tag=automatic-speech-recognition&language=en&search=low-latency&limit=1000&sort=downloads`
- Results looked at: 1
- Models added: `vanshnawander/sapc2-streaming-fastconformer-114m-low-latency`
- Notes: The language=en parameter appears to have no effect: the unfiltered query returned the same
  list. 1 hit: vanshnawander/sapc2-streaming-fastconformer-114m-low-latency (also found via
  streaming).

### hf-12

- Date: 2026-12-07
- Source: Hugging Face Hub API (models search)
- Query or list:
  `https://huggingface.co/api/models?pipeline_tag=automatic-speech-recognition&search=low-latency&limit=1000&sort=downloads`
- Results looked at: 1
- Models added: none
- Notes: No language filter. Result list identical to the language=en entry (the language parameter
  did not change the hit list). 1 hit: vanshnawander/sapc2-streaming-fastconformer-114m-low-latency
  (also found via streaming).

### hf-13

- Date: 2026-12-07
- Source: Hugging Face model cards followed from cards already read
- Query or list:
  `https://huggingface.co/nvidia/parakeet_realtime_eou_120m-v1/raw/main/README.md` ;
  `https://huggingface.co/GilgameshWind/X-ASR-zh-en/raw/main/README.md` ;
  `https://huggingface.co/Zengwei/icefall-asr-librispeech-streaming-zipformer-2023-05-17/raw/main/README.md`
  ;
  `https://huggingface.co/D-Keqi/espnet_asr_train_asr_streaming_transformer_raw_en_bpe500_sp_valid.acc.ave/raw/main/README.md`
  ; `https://huggingface.co/TalTechNLP/streaming-zipformer-large.et-en/raw/main/README.md`
- Results looked at: 5
- Models added: none
- Notes: Follow-up reads of base/original repos named on cards from hf-01/hf-07 (Parakeet EOU and
  X-ASR rows are credited to the entry whose card linked them). Others recorded as
  conversions/borderline. nvidia/parakeet-realtime-eou-120m-v1 (hyphen) returns 401; the real id
  uses underscores.

### hf-14

- Date: 2026-12-07
- Source: Hugging Face, follow-up read of the upstream named in the card of
  `mobilebytesensei/betterflow-english-streaming-transducer` (found in hf-01; left out as a mirror)
- Query or list: `https://huggingface.co/api/models/Banafo/Kroko-ASR` and
  `https://huggingface.co/Banafo/Kroko-ASR/raw/main/README.md`
- Results looked at: 1
- Models added: `Banafo/Kroko-ASR/Kroko-EN-Community-64-L-Streaming-001`,
  `Banafo/Kroko-ASR/Kroko-EN-Community-128-L-Streaming-001`
- Notes: added after the pre-commit check of T1 found that the mirror's original was public. One
  repository holds several checkpoints as files; the English streaming ones are the two rows, keyed
  by repository and file name. The card says the models work "with WebSockets for streaming".

### sherpa-01

- Date: 2026-12-07
- Source: k2-fsa sherpa-onnx docs
- Query or list:
  `https://k2-fsa.github.io/sherpa/onnx/pretrained_models/online-transducer/index.html`
- Results looked at: 1
- Models added: none
- Notes: Index page only; follows to the three sub-lists (zipformer, conformer, lstm).

### sherpa-02

- Date: 2026-12-07
- Source: k2-fsa sherpa-onnx docs
- Query or list:
  `https://k2-fsa.github.io/sherpa/onnx/pretrained_models/online-transducer/zipformer-transducer-models.html`
- Results looked at: 20
- Models added: `Zengwei/icefall-asr-librispeech-pruned-transducer-stateless7-streaming-2022-12-29`,
  `desh2608/icefall-asr-librispeech-pruned-transducer-stateless7-streaming-small`,
  `pfluo/k2fsa-zipformer-chinese-english-mixed`, `csukuangfj/k2fsa-zipformer-bilingual-zh-en-t`
- Also found: `Zengwei/icefall-asr-librispeech-streaming-zipformer-2023-05-17`,
  `marcoyang/icefall-libri-giga-pruned-transducer-stateless7-streaming-2023-04-04`
- Notes: Page names the icefall original for each English ONNX export. Excluded: zh, ko, fr, bn,
  multi-zh-hans, wenetspeech zipformers (not English).

### sherpa-03

- Date: 2026-12-07
- Source: k2-fsa sherpa-onnx docs
- Query or list:
  `https://k2-fsa.github.io/sherpa/onnx/pretrained_models/online-transducer/conformer-transducer-models.html`
- Results looked at: 1
- Models added: none
- Notes: Only sherpa-onnx-streaming-conformer-zh (Chinese); no English.

### sherpa-04

- Date: 2026-12-07
- Source: k2-fsa sherpa-onnx docs
- Query or list:
  `https://k2-fsa.github.io/sherpa/onnx/pretrained_models/online-transducer/lstm-transducer-models.html`
- Results looked at: 2
- Models added: `csukuangfj/icefall-asr-librispeech-lstm-transducer-stateless2-2022-09-03`
- Notes: English LSTM export sherpa-onnx-lstm-en-2023-02-17 names no HF original; original found in
  icefall list (icefall-01). Chinese LSTM excluded.

### sherpa-05

- Date: 2026-12-07
- Source: k2-fsa sherpa-onnx docs
- Query or list: `https://k2-fsa.github.io/sherpa/onnx/pretrained_models/online-ctc/index.html`
- Results looked at: 1
- Models added: none
- Notes: Index only.

### sherpa-06

- Date: 2026-12-07
- Source: k2-fsa sherpa-onnx docs
- Query or list:
  `https://k2-fsa.github.io/sherpa/onnx/pretrained_models/online-ctc/zipformer-ctc-models.html`
- Results looked at: 7
- Models added: none
- Notes: All Chinese (multi-zh-hans, zh 2025, small-ctc-zh); excluded. T-One CTC page
  (online-ctc/t-one-ctc-models.html) also read: Russian only.

### sherpa-07

- Date: 2026-12-07
- Source: k2-fsa sherpa-onnx docs
- Query or list:
  `https://k2-fsa.github.io/sherpa/onnx/pretrained_models/online-paraformer/paraformer-models.html`
- Results looked at: 2
- Models added: `dengcunqin/speech_paraformer-large_asr_nat-zh-cantonese-en-16k-vocab8501-online`
- Notes: Bilingual zh-en and trilingual zh-yue-en streaming paraformer. Bilingual original (damo
  ModelScope card) is titled Chinese general; left borderline.

### sherpa-08

- Date: 2026-12-07
- Source: k2-fsa sherpa-onnx docs
- Query or list: `https://k2-fsa.github.io/sherpa/onnx/pretrained_models/small-online-models.html`
- Results looked at: 5
- Models added: none
- Notes: Small-models page repeats 20M English zipformer and small bilingual; both already added via
  sherpa-02.

### sherpa-09

- Date: 2026-12-07
- Source: k2-fsa sherpa-onnx docs
- Query or list: `https://k2-fsa.github.io/sherpa/onnx/pretrained_models/index.html`
- Results looked at: 1
- Models added: none
- Notes: Top-level pretrained-models page; section outline checked for other online English families
  (none beyond the above; offline lists out of scope).

### icefall-01

- Date: 2026-12-07
- Source: icefall docs / RESULTS.md
- Query or list:
  `https://github.com/k2-fsa/icefall/blob/6e15e85cd0792f89d64907dc31226f3d54ccecea/egs/librispeech/ASR/RESULTS.md`
  `(egs/librispeech/ASR/RESULTS.md,` master 6e15e85)
- Results looked at: 24
- Models added: `marcoyang/icefall-libri-giga-pruned-transducer-stateless7-streaming-6M-2023-04-03`,
  `Zengwei/icefall-asr-librispeech-lstm-transducer-stateless3-2022-09-28`,
  `Zengwei/icefall-asr-librispeech-lstm-transducer-stateless-2022-08-18`,
  `Zengwei/icefall-asr-librispeech-conv-emformer-transducer-stateless2-2022-07-05`,
  `Zengwei/icefall-asr-librispeech-conv-emformer-transducer-stateless2-larger-latency-2022-07-06`,
  `Zengwei/icefall-asr-librispeech-conv-emformer-transducer-stateless-2022-06-11`,
  `csukuangfj/icefall-asr-librispeech-pruned-stateless-emformer-rnnt2-2022-06-01`,
  `pkufool/icefall_librispeech_streaming_pruned_transducer_stateless_20220625`,
  `pkufool/icefall_librispeech_streaming_pruned_transducer_stateless2_20220625`,
  `pkufool/icefall_librispeech_streaming_pruned_transducer_stateless3_giga_0.5_20220625`,
  `pkufool/icefall_librispeech_streaming_pruned_transducer_stateless3_giga_0.9_20220625`,
  `pkufool/icefall_librispeech_streaming_pruned_transducer_stateless4_20220625`,
  `pkufool/icefall_librispeech_streaming_pruned_transducer_stateless5_20220729`
- Notes: Streaming sections: streaming Zipformer (4 already via sherpa), LSTM x3, Conv-Emformer x3,
  Emformer, streaming Conformer x6. Non-streaming zipformer/CTC sections excluded. The 6M Zipformer
  is new here.

### icefall-02

- Date: 2026-12-07
- Source: icefall RESULTS.md files
- Query or list:
  `https://github.com/k2-fsa/icefall/blob/master/egs/gigaspeech/ASR/RESULTS.md,`
  `https://github.com/k2-fsa/icefall/blob/master/egs/tedlium3/ASR/RESULTS.md,`
  `https://github.com/k2-fsa/icefall/blob/master/egs/swbd/ASR/RESULTS.md,`
  `https://github.com/k2-fsa/icefall/blob/master/egs/ami/ASR/RESULTS.md,`
  `https://github.com/k2-fsa/icefall/blob/master/egs/spgispeech/ASR/RESULTS.md,`
  `https://github.com/k2-fsa/icefall/blob/master/egs/libriheavy/ASR/RESULTS.md,`
  `https://github.com/k2-fsa/icefall/blob/master/egs/commonvoice/ASR/RESULTS.md,`
  `https://github.com/k2-fsa/icefall/blob/master/egs/multi_zh_en/ASR/RESULTS.md,`
  `https://github.com/k2-fsa/icefall/blob/master/egs/multi_ja_en/ASR/RESULTS.md`
- Results looked at: 9
- Models added: none
- Notes: No streaming English checkpoint: gigaspeech/tedlium3/swbd/ami/spgispeech/libriheavy list
  only non-streaming; commonvoice streaming is French; multi_zh_en and multi_ja_en non-streaming.

### icefall-03

- Date: 2026-12-07
- Source: icefall docs
- Query or list:
  `https://k2-fsa.github.io/icefall/huggingface/pretrained-models.html` and
  `https://k2-fsa.github.io/icefall/recipes/Streaming-ASR/librispeech/index.html` and
  `.../lstm_pruned_stateless_transducer.html`
- Results looked at: 3
- Models added: none
- Notes: Docs point to the RESULTS.md files; LSTM page states the model is suitable for
  streaming/online ASR (used as evidence for lstm_transducer_stateless2).

### arxiv-01

- Date: 2026-12-07
- Source: arXiv API (https://export.arxiv.org/api/query), sortBy=submittedDate desc,
  max_results=100; only 2023-2026 entries kept
- Query or list: `search_query=abs:"streaming" AND abs:"speech recognition"`
- Results looked at: 100
- Models added: `VISAI-AI/visai-openspeech-streaming-flash-preview`
- Also found: `mistralai/Voxtral-Mini-4B-Realtime-2602`, `nvidia/parakeet-unified-en-0.6b`
- Notes: Many off-topic hits (video, TTS); ASR hits screened by abstract and HTML for released
  weights.

### arxiv-02

- Date: 2026-12-07
- Source: arXiv API (https://export.arxiv.org/api/query), sortBy=submittedDate desc,
  max_results=100; only 2023-2026 entries kept
- Query or list: `search_query=abs:"streaming ASR"`
- Results looked at: 97
- Models added: `kyutai/stt-2.6b-en`
- Also found: `nvidia/stt_en_fastconformer_hybrid_large_streaming_multi`
- Notes: Most papers do not release weights; counted only.

### arxiv-03

- Date: 2026-12-07
- Source: arXiv API (https://export.arxiv.org/api/query), sortBy=submittedDate desc,
  max_results=100; only 2023-2026 entries kept
- Query or list: `search_query=abs:"simultaneous speech recognition"`
- Results looked at: 3
- Models added: none
- Notes: No weights.

### arxiv-04

- Date: 2026-12-07
- Source: arXiv API (https://export.arxiv.org/api/query), sortBy=submittedDate desc,
  max_results=100; only 2023-2026 entries kept
- Query or list: `search_query=abs:"cache-aware"`
- Results looked at: 100
- Models added: none
- Notes: Mostly off-topic; no new weights.

### arxiv-05

- Date: 2026-12-07
- Source: arXiv API (https://export.arxiv.org/api/query), sortBy=submittedDate desc,
  max_results=100; only 2023-2026 entries kept
- Query or list: `search_query=abs:"low-latency speech recognition"`
- Results looked at: 1
- Models added: none
- Notes: No weights.

### arxiv-06

- Date: 2026-12-07
- Source: arXiv API (https://export.arxiv.org/api/query), sortBy=submittedDate desc,
  max_results=100; only 2023-2026 entries kept
- Query or list: `search_query=abs:"streaming speech recognition" AND abs:"open-source"`
- Results looked at: 2
- Models added: `netease-youdao/Confucius4-R2T2`
- Notes: Confucius4-R2T2 (weights on HF).

### arxiv-07

- Date: 2026-12-07
- Source: arXiv API (https://export.arxiv.org/api/query), sortBy=submittedDate desc,
  max_results=100; only 2023-2026 entries kept
- Query or list:
  `search_query=abs:"real-time"` AND `abs:"speech` recognition" AND `abs:"streaming"` AND
  `abs:"English"`
- Results looked at: 15
- Models added: `lokutor-ai/oido-ctc-small-stream-int8`, `lokutor-ai/oido-v2-realtime-int4`,
  `x-square-robot/X2Streaming-ASR-4B-1009`
- Notes: Oido (English streaming CTC for ESP32), X2Streaming-ASR.

### arxiv-08

- Date: 2026-12-07
- Source: arXiv API (https://export.arxiv.org/api/query), sortBy=submittedDate desc,
  max_results=100; only 2023-2026 entries kept
- Query or list: `search_query=abs:"streaming" AND abs:"ASR" AND abs:"checkpoints"`
- Results looked at: 10
- Models added: none
- Notes: Parakeet-unified, Swanada (no weights id), others off-topic.

## Conversions (no row)

- `FluidInference/nemotron-speech-streaming-en-0.6b-coreml`: CoreML copy of
  `nvidia/nemotron-speech-streaming-en-0.6b`
- `Rekody/rekody-streaming-en-0.6b-int8`: int8 ONNX copy of
  `nvidia/nemotron-speech-streaming-en-0.6b`
- `handy-computer/nemotron-speech-streaming-en-0.6b-gguf`: GGUF (by name only; card not read) copy
  of `nvidia/nemotron-speech-streaming-en-0.6b`
- `handy-computer/nemotron-3.5-asr-streaming-0.6b-gguf`: GGUF (by name only; card not read) copy of
  `nvidia/nemotron-3.5-asr-streaming-0.6b`
- `mlx-community/nemotron-3.5-asr-streaming-0.6b`: MLX (by name only; card not read) copy of
  `nvidia/nemotron-3.5-asr-streaming-0.6b`
- `runanywhere/nemotron_asr_streaming_HNPU`: HNPU prebuilt artifacts copy of
  `nvidia/nemotron-3.5-asr-streaming-0.6b`
- `coder543/nemotron-3.5-asr-streaming-0.6b-glade`: Glade / Apple Core AI assets, W8A16 copy of
  `nvidia/nemotron-3.5-asr-streaming-0.6b`
- `nenad1002/nemotron-3.5-asr-streaming-0.6b`: INT4 ONNX (card says quantized INT4 ONNX version)
  copy of `nvidia/nemotron-3.5-asr-streaming-0.6b`
- `handy-computer/multitalker-parakeet-streaming-0.6b-v1-gguf`: GGUF (by name only; card not read)
  copy of `nvidia/multitalker-parakeet-streaming-0.6b-v1`
- `FluidInference/parakeet-realtime-eou-120m-coreml`: CoreML copy of
  `nvidia/parakeet_realtime_eou_120m-v1`
- `mobilebytesensei/betterflow-en-streaming-fastconformer`: ONNX for sherpa-onnx copy of
  `nvidia/stt_en_fastconformer_hybrid_large_streaming_multi`
- `VoxRT/streaming-medium-pc-vxrt`: VoxRT runtime build copy of
  `nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc`
- `handy-computer/moonshine-streaming-tiny-gguf`: GGUF (by name only; card not read) copy of
  `moonshine-ai/moonshine-streaming-tiny`
- `handy-computer/moonshine-streaming-small-gguf`: GGUF (by name only; card not read) copy of
  `moonshine-ai/moonshine-streaming-small`
- `handy-computer/moonshine-streaming-medium-gguf`: GGUF (by name only; card not read) copy of
  `moonshine-ai/moonshine-streaming-medium`
- `eustlb/moonshine-streaming-tiny`: Transformers-format copy (card is an unfilled template; judged
  by name only) copy of `moonshine-ai/moonshine-streaming-tiny`
- `eustlb/moonshine-streaming-small`: Transformers-format copy (by name only) copy of
  `moonshine-ai/moonshine-streaming-small`
- `eustlb/moonshine-streaming-medium`: Transformers-format copy (by name only) copy of
  `moonshine-ai/moonshine-streaming-medium`
- `audio-cpp/VibeVoice-ASR-Streaming-7B-GGUF`: GGUF copy of `microsoft/VibeVoice-ASR-Streaming-7B`
- `vibevoice/VibeVoice-ASR-Streaming-7B`: re-upload under the vibevoice org (card near-identical)
  copy of `microsoft/VibeVoice-ASR-Streaming-7B`
- `vibevoice/VibeVoice-ASR-Streaming-1.5B`: re-upload under the vibevoice org (card near-identical)
  copy of `microsoft/VibeVoice-ASR-Streaming-1.5B`
- `handy-computer/Voxtral-Mini-4B-Realtime-2602-gguf`: GGUF (by name only; card not read) copy of
  `mistralai/Voxtral-Mini-4B-Realtime-2602`
- `ggml-org/Voxtral-Mini-4B-Realtime-2602-GGUF`: GGUF (by name only; card not read) copy of
  `mistralai/Voxtral-Mini-4B-Realtime-2602`
- `onnx-community/Voxtral-Mini-4B-Realtime-2602-ONNX`: ONNX (by name only; card not read) copy of
  `mistralai/Voxtral-Mini-4B-Realtime-2602`
- `mlx-community/Voxtral-Mini-4B-Realtime-2602-4bit`: MLX 4-bit (by name only; card not read) copy
  of `mistralai/Voxtral-Mini-4B-Realtime-2602`
- `D-Keqi/espnet_asr_train_asr_streaming_transformer_raw_en_bpe500_sp_valid.acc.ave`: original
  upload by Keqi Deng that the espnet card says it re-uploads (card is 15 bytes) copy of
  `espnet/tedlium2_streaming_transformer`
- `csukuangfj/sherpa-onnx-streaming-zipformer-en-2023-06-26`: ONNX (sherpa-onnx) copy of
  `Zengwei/icefall-asr-librispeech-streaming-zipformer-2023-05-17`
- `csukuangfj/sherpa-onnx-streaming-zipformer-en-2023-06-21`: ONNX (sherpa-onnx) copy of
  `marcoyang/icefall-libri-giga-pruned-transducer-stateless7-streaming-2023-04-04`
- `csukuangfj/sherpa-onnx-streaming-zipformer-en-2023-02-21`: ONNX (sherpa-onnx) copy of
  `Zengwei/icefall-asr-librispeech-pruned-transducer-stateless7-streaming-2022-12-29`
- `csukuangfj/sherpa-onnx-streaming-zipformer-en-20M-2023-02-17`: ONNX (sherpa-onnx) copy of
  `desh2608/icefall-asr-librispeech-pruned-transducer-stateless7-streaming-small`
- `csukuangfj/k2fsa-zipformer-chinese-english-mixed`: HF fork (same weights, forked per its card)
  copy of `pfluo/k2fsa-zipformer-chinese-english-mixed`
- `csukuangfj/sherpa-onnx-streaming-zipformer-bilingual-zh-en-2023-02-20`: ONNX (sherpa-onnx) copy
  of `pfluo/k2fsa-zipformer-chinese-english-mixed`
- `csukuangfj/sherpa-onnx-streaming-zipformer-small-bilingual-zh-en-2023-02-16`: ONNX (sherpa-onnx)
  copy of `csukuangfj/k2fsa-zipformer-bilingual-zh-en-t`
- `csukuangfj/sherpa-onnx-lstm-en-2023-02-17`: ONNX (sherpa-onnx); original linked by PR 558 on both
  sherpa page and HF card copy of
  `csukuangfj/icefall-asr-librispeech-lstm-transducer-stateless2-2022-09-03`
- `csukuangfj/sherpa-onnx-streaming-paraformer-trilingual-zh-cantonese-en`: ONNX (sherpa-onnx) copy
  of `dengcunqin/speech_paraformer-large_asr_nat-zh-cantonese-en-16k-vocab8501-online`

## Looked at and left out

Models a search turned up that the entry rule left out on a close call.

- `nvidia/nemotron-speech-streaming-en-0.6b@nemotron-speech-streaming-jan2026`
  (https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b/tree/nemotron-speech-streaming-jan2026):
  Older Jan 2026 checkpoint is a branch of the same repo, not a separate model_id; the card says it
  is the earlier weights. Author may want it as its own row.
- `nvidia/parakeet-tdt-0.6b-v3` (https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3): Offline model
  card; NVIDIA only documents a chunked-inference example script ("Streaming with Parakeet models"),
  not a streaming-trained model.
- `nvidia/NVIDIA-Nemotron-3.5-Transcribe-30B-A4B`
  (https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Transcribe-30B-A4B): Card says "This is an
  offline model."
- `khanhld/chunkformer-large-en-libri-960h`
  (https://huggingface.co/khanhld/chunkformer-large-en-libri-960h): Card says chunk-based long-form
  transcription, never says it streams; same for khanhld/chunkformer-ctc-small-libri-960h-stream-dct
  (only the repo name contains 'stream').
- `speechcatcher/wordcab_speechcatcher_english_espnet_streaming_transformer_35k_train_size_m_raw_en_bpe1024`
  (https://huggingface.co/speechcatcher/wordcab_speechcatcher_english_espnet_streaming_transformer_35k_train_size_m_raw_en_bpe1024):
  Name and ESPnet config say streaming_transformer, but the auto-generated card has no sentence
  saying it streams. The \_size_l sibling is the same.
- `eml914/streaming_transformer_asr_librispeech`
  (https://huggingface.co/eml914/streaming_transformer_asr_librispeech): Streaming only in the
  ESPnet config name; no prose claim in the card.
- `hchung1017/gigaspeech_streaming_conformer`
  (https://huggingface.co/hchung1017/gigaspeech_streaming_conformer): Streaming only in config
  names; card is raw ESPnet log (mixed ko/en config names); no prose claim.
- `mobilebytesensei/betterflow-english-streaming-transducer`
  (https://huggingface.co/mobilebytesensei/betterflow-english-streaming-transducer): Card says
  streaming zipformer2 transducer but it is a mirror of Banafo's (Kroko) deleted upstream artifact,
  non-commercial; publisher claim is the mirror's, not the trainer's. Original not found in my
  logged searches.
- `hencohen83/zipformer2-66m-streaming-en-litert`
  (https://huggingface.co/hencohen83/zipformer2-66m-streaming-en-litert): LiteRT conversion of
  Zengwei/icefall-asr-librispeech-streaming-zipformer-2023-05-17, whose card is 75 bytes with no
  streaming claim; icefall lists belong to another researcher.
- `wgb14/icefall-asr-gigaspeech-pruned-transducer-stateless5-streaming`
  (https://huggingface.co/wgb14/icefall-asr-gigaspeech-pruned-transducer-stateless5-streaming): Card
  has tags only, no streaming claim in text, and `egs/gigaspeech/ASR/RESULTS.md` in `k2-fsa/icefall`
  (master, read 2026-12-07) does not list it.
- `Hebrish/Nemotron-Speech-Streaming-EN-0.6B-English-Hebrew-Codeswitching`
  (https://huggingface.co/Hebrish/Nemotron-Speech-Streaming-EN-0.6B-English-Hebrew-Codeswitching):
  Gated; card unreadable (HF API tags streaming-asr). Probably a fine-tune of
  nvidia/nemotron-speech-streaming-en-0.6b.
- `pltobing/nemo-asr-cache-aware-streaming-1120ms-en-onnx`
  (https://huggingface.co/pltobing/nemo-asr-cache-aware-streaming-1120ms-en-onnx): Gated; card
  unreadable. API tags: streaming-asr, NeMo, ONNX; likely ONNX export of an NVIDIA cache-aware model
  (560ms sibling too).
- `nur-dev/realtime-streaming-asr-kk-ru-en`
  (https://huggingface.co/nur-dev/realtime-streaming-asr-kk-ru-en): Gated; card unreadable.
  Kazakh-Russian-English.
- `acul3/zapformer-id-en-streaming` (https://huggingface.co/acul3/zapformer-id-en-streaming): Gated;
  card unreadable. Indonesian-English.
- `anmol-unitmole/streaming-speech-recognition-whisper-encoder-decoder-model`
  (https://huggingface.co/anmol-unitmole/streaming-speech-recognition-whisper-encoder-decoder-model):
  Whisper tiny.en wrapped for browser; Whisper derivative with no native streaming claim by
  publisher.
- `TalTechNLP/streaming-zipformer-large.et-en`
  (https://huggingface.co/TalTechNLP/streaming-zipformer-large.et-en): Card calls it an Estonian
  streaming model; English is only ~500 h of Whisper-labelled data. English use not claimed.
  Icefall.
- `vertox-ai/voxtral-streaming-asr` (https://huggingface.co/vertox-ai/voxtral-streaming-asr):
  Serving stack around mistralai/Voxtral-Mini-4B-Realtime-2602 (a wrapper, not a checkpoint).
- `damo/speech_paraformer_asr_nat-zh-cn-16k-common-vocab8404-online`
  (https://www.modelscope.cn/models/damo/speech_paraformer_asr_nat-zh-cn-16k-common-vocab8404-online/summary):
  Sherpa page calls its ONNX export bilingual zh-en; the ModelScope API title says Chinese general
  real-time model and names no English; English support not shown by publisher. Export:
  csukuangfj/sherpa-onnx-streaming-paraformer-bilingual-zh-en
- `WhisperRT (tomer9080/WhisperRT-Streaming; arXiv 2508.12301)`
  (https://github.com/tomer9080/WhisperRT-Streaming): Whisper-derived and called causal streaming by
  its authors, but README names no HF model id (hosted behind a token); no identifier to confirm.
  The publisher's checkpoint was found on Hugging Face by hf-01 and is the row
  `MLSpeech/WhisperRT-Streaming`.
- `Moonshine v2 (arXiv 2602.12241)` (https://arxiv.org/abs/2602.12241): Paper and
  github.com/moonshine-ai/moonshine read, but no HF model id found in a source I read; HF
  researchers should cover it.
- `Swanada (arXiv 2611.13814)` (https://github.com/hemanth/swanada): Streaming Indian-English/Indic
  system from a GitHub CLI; no model id or weights page found.
- `lokutor-ai/oido-ctc-small-int8, lokutor-ai/oido-ctc-small-int4`
  (https://huggingface.co/lokutor-ai/oido-ctc-small-int8): Card table says utterance only, not
  streaming.

## Expanded round

`not run`: after T3, `summary.csv` (commit f5dfef4) has 9 rows with `eligible = yes`, and T4 runs
only when fewer than two rows are eligible.
