# Val run record

- WER: 34.05% (615 errors in 1806 words, 361 clips)
- Insertions / deletions / substitutions: 94 / 42 / 479
- Fully correct clips: 152 (42%)

## By words in the reference

| Words in reference | Clips | Words | Errors | WER | Clips fully correct |
| ------------------ | ----- | ----- | ------ | --- | ------------------- |
| 1-3 | 112 | 259 | 127 | 49.0% | 48% (54 of 112) |
| 4-7 | 191 | 973 | 274 | 28.2% | 48% (91 of 191) |
| 8-12 | 48 | 419 | 159 | 37.9% | 15% (7 of 48) |
| 13 or more | 10 | 155 | 55 | 35.5% | 0% (0 of 10) |
| All | 361 | 1806 | 615 | 34.1% | 42% (152 of 361) |

## Run

- Decoding: beam 1, temperature 0.0
- Text normalization: textnorm_v2
- Base model: openai/whisper-small.en
- Adapter sha256: db99a5974c74a2696dbb9ef14b527fb3c50f0630a00c17f09419cca2796dcfc6
- Runtime: hf-peft on cpu
- Manifest sha256: 4f101755c94ed9a16b7cb5706e29cde6573aecd521ecc9b09fb811110d8e0f23
- Git commit: 7a0ce93918be12d9e2f8101f046846b2ca13e148
- Timestamp: 2026-12-04T03:06:37Z

## Reproduction

- Compared with: results/M7_feedback_finetune/predictions.csv
- Clips compared: 361, different: 0
- Identical: yes
