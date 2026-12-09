# S3-M1 T12 pilot checklist

Pilot recorded on 2026-12-09 with T4's current defaults, in three sessions from three pilot
sheets: 15 prompts (3 per length layer), then 5 prompts (1 per layer) for the warning, resume
and skip cases the first session did not reach, then 1 prompt for Skip itself. 29 takes, 20
kept, 1 skipped. Numbers are in `pilot_summary.json`. The pilot audio is not in Dataset v2.

| Item                         | Result | Notes                                                                                                                                                                                                                                           |
| ---------------------------- | ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Settings shown and all false | ok     | `echoCancellation`, `noiseSuppression` and `autoGainControl` false in every `session.json`; the page refuses to start otherwise                                                                                                                 |
| Mono                         | ok     | `channelCount` 1 in every session                                                                                                                                                                                                               |
| Microphone label             | ok     | the built-in MacBook Pro microphone in every session                                                                                                                                                                                            |
| AudioWorklet capture         | ok     | sample rate 48000 in the track and the WAVs; `gap_ms` between −4.6 and 6.7 ms over all 29 takes                                                                                                                                                 |
| Check results and buttons    | ok     | `fail` shown 5 times (too quiet; too quiet with a word-count warning), `warn` once (long for its words); Skip offered only after `fail`, as T5 sets                                                                                             |
| Decisions                    | ok     | Keep, Re-record and Skip each used; a take with a warning kept; `sessions.csv` counts them (kept 20, with a warning 1, skipped 1, discarded 7)                                                                                                  |
| Resume                       | ok     | page reloaded 3 times in the second session; each continued at the right prompt, and the 2 takes without a decision were marked `interrupted`                                                                                                   |
| Ending                       | ok     | all three sessions `ended`, one `sessions.csv` row each, `closed_early` false                                                                                                                                                                   |
| Text-only feedback           | ok     | the author read every message, including `fail` and `warn`, and understood them (author, 2026-12-09)                                                                                                                                            |
| A long take                  | ok     | two takes of 24.0 s kept, under the 30 s limit                                                                                                                                                                                                  |
| Recordings                   | ok     | replaces listening (author, 2026-12-09): waveform plots of all 20 kept takes show speech with silence before and after it, no cut and no clipping; the S1-M7 model recognized every kept take, with word errors on domain terms (2 of 20 exact) |

## What the pilot found

- **Skip needs a failed take first.** Skip is offered only after `fail` (T5, author
  2026-12-02). To skip a prompt, the author presses Record and then Stop at once, which fails as
  too short or too quiet. The author keeps this (2026-12-09).
- **The stop press is audible.** Every take ends with a short sound about 50–100 ms long, about
  15 dB above the room's silence and 15 dB below speech, after 0.1–0.5 s of silence. It is the
  Stop press, not speech that was cut.
- **Pace.** About one word per second (kept takes: median 0.97 s per word), as T4 assumed.
  About 2.6 s pass between one take and the next. The first session took 6 min 47 s for 15
  prompts, including the forced cases.
