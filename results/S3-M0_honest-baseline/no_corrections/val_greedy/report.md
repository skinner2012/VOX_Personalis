# Val run record

- WER: 34.88% (630 errors in 1806 words, 361 clips)
- Insertions / deletions / substitutions: 95 / 47 / 488
- Fully correct clips: 146 (40%)

## By words in the reference

| Words in reference | Clips | Words | Errors | WER | Clips fully correct |
| ------------------ | ----- | ----- | ------ | --- | ------------------- |
| 1-3 | 112 | 259 | 123 | 47.5% | 48% (54 of 112) |
| 4-7 | 191 | 973 | 293 | 30.1% | 45% (85 of 191) |
| 8-12 | 48 | 419 | 156 | 37.2% | 15% (7 of 48) |
| 13 or more | 10 | 155 | 58 | 37.4% | 0% (0 of 10) |
| All | 361 | 1806 | 630 | 34.9% | 40% (146 of 361) |

## Run

- Decoding: beam 1, temperature 0.0
- Text normalization: textnorm_v2
- Base model: openai/whisper-small.en
- Adapter sha256: 9550d0ed29e26dabee45deada3475b764ba4a50d6aca1b0949bb6aabe1903236
- Runtime: hf-peft on cpu
- Manifest sha256: 4f101755c94ed9a16b7cb5706e29cde6573aecd521ecc9b09fb811110d8e0f23
- Git commit: 4e4c87c475adee31dcbdaa8e145679700aa9d936
- Timestamp: 2026-12-04T04:49:06Z
