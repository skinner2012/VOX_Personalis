# Val run record

- WER: 40.20% (527 errors in 1311 words, 100 clips)
- Insertions / deletions / substitutions: 83 / 35 / 409
- Fully correct clips: 12 (12%)

## By words in the reference

| Words in reference | Clips | Words | Errors | WER | Clips fully correct |
| ------------------ | ----- | ----- | ------ | --- | ------------------- |
| 1-3 | 10 | 19 | 10 | 52.6% | 60% (6 of 10) |
| 4-7 | 15 | 91 | 38 | 41.8% | 27% (4 of 15) |
| 8-12 | 25 | 256 | 82 | 32.0% | 8% (2 of 25) |
| 13 or more | 50 | 945 | 397 | 42.0% | 0% (0 of 50) |
| All | 100 | 1311 | 527 | 40.2% | 12% (12 of 100) |

## Run

- Decoding: beam 1, temperature 0.0
- Text normalization: textnorm_v2
- Base model: openai/whisper-small.en
- Adapter sha256: db99a5974c74a2696dbb9ef14b527fb3c50f0630a00c17f09419cca2796dcfc6
- Runtime: hf-peft on cpu
- Manifest sha256: ec7c16f4141be10bf2ffcca2caa41ace98fe7bedbe055271dc477fa97e7707a8
- Git commit: 6483ed99f62c515e0ced3ca8983451b1c460bd96
- Timestamp: 2026-12-18T21:28:51Z
