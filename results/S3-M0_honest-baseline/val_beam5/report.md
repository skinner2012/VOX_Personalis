# Val run record

- WER: 30.84% (557 errors in 1806 words, 361 clips)
- Insertions / deletions / substitutions: 100 / 30 / 427
- Fully correct clips: 159 (44%)

## By words in the reference

| Words in reference | Clips | Words | Errors | WER | Clips fully correct |
| ------------------ | ----- | ----- | ------ | --- | ------------------- |
| 1-3 | 112 | 259 | 126 | 48.6% | 51% (57 of 112) |
| 4-7 | 191 | 973 | 240 | 24.7% | 49% (93 of 191) |
| 8-12 | 48 | 419 | 139 | 33.2% | 19% (9 of 48) |
| 13 or more | 10 | 155 | 52 | 33.5% | 0% (0 of 10) |
| All | 361 | 1806 | 557 | 30.8% | 44% (159 of 361) |

## Run

- Decoding: beam 5, temperature 0.0
- Text normalization: textnorm_v2
- Base model: openai/whisper-small.en
- Adapter sha256: db99a5974c74a2696dbb9ef14b527fb3c50f0630a00c17f09419cca2796dcfc6
- Runtime: hf-peft on cpu
- Manifest sha256: 4f101755c94ed9a16b7cb5706e29cde6573aecd521ecc9b09fb811110d8e0f23
- Git commit: 9d22c7e4adf1e5c8222b41e753040c1869fe95e4
- Timestamp: 2026-12-04T03:12:05Z
