# Val run record

- WER: 47.95% (866 errors in 1806 words, 361 clips)
- Insertions / deletions / substitutions: 162 / 66 / 638
- Fully correct clips: 110 (30%)

## By words in the reference

| Words in reference | Clips | Words | Errors | WER | Clips fully correct |
| ------------------ | ----- | ----- | ------ | --- | ------------------- |
| 1-3 | 112 | 259 | 162 | 62.5% | 38% (42 of 112) |
| 4-7 | 191 | 973 | 433 | 44.5% | 33% (63 of 191) |
| 8-12 | 48 | 419 | 204 | 48.7% | 10% (5 of 48) |
| 13 or more | 10 | 155 | 67 | 43.2% | 0% (0 of 10) |
| All | 361 | 1806 | 866 | 48.0% | 30% (110 of 361) |

## Run

- Decoding: beam 1, temperature 0.0
- Text normalization: textnorm_v2
- Base model: openai/whisper-small.en
- Adapter sha256: b8207e07a784b282d9d234a213bf2703d9f5995d5a3fb8cafa9b7d7def33d40f
- Runtime: hf-peft on cpu
- Manifest sha256: 4f101755c94ed9a16b7cb5706e29cde6573aecd521ecc9b09fb811110d8e0f23
- Git commit: 9d22c7e4adf1e5c8222b41e753040c1869fe95e4
- Timestamp: 2026-12-04T03:14:17Z
