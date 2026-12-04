# Test run record

- WER: 37.30% (684 errors in 1834 words, 365 clips)
- Insertions / deletions / substitutions: 130 / 43 / 511
- Fully correct clips: 131 (36%)

## By words in the reference

| Words in reference | Clips | Words | Errors | WER | Clips fully correct |
| ------------------ | ----- | ----- | ------ | --- | ------------------- |
| 1-3 | 119 | 277 | 132 | 47.7% | 44% (52 of 119) |
| 4-7 | 193 | 994 | 364 | 36.6% | 38% (74 of 193) |
| 8-12 | 40 | 359 | 131 | 36.5% | 10% (4 of 40) |
| 13 or more | 13 | 204 | 57 | 27.9% | 8% (1 of 13) |
| All | 365 | 1834 | 684 | 37.3% | 36% (131 of 365) |

## Run

- Decoding: beam 1, temperature 0.0
- Text normalization: textnorm_v2
- Base model: openai/whisper-small.en
- Adapter sha256: db99a5974c74a2696dbb9ef14b527fb3c50f0630a00c17f09419cca2796dcfc6
- Runtime: hf-peft on cpu
- Manifest sha256: 4f101755c94ed9a16b7cb5706e29cde6573aecd521ecc9b09fb811110d8e0f23
- Git commit: 183faa4eec7bc5493534628dcbcd0e7d3f15dade
- Timestamp: 2026-12-04T03:54:22Z
