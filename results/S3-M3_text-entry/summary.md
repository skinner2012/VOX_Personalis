# S3-M3 summary: how word-by-word text gets into a field

What the recorded tests of 2026-12-29 show, per way of putting dictated text into a field. It
chooses nothing: the choice is the author's (T12 of `docs/tasks/S3-M3-text-entry.md`). The ways,
the streams and the pass conditions are defined in T1 of that file; how other tools do it is in
`survey.md`.

## In short

- `floating_after_polish`, `confirmed` and `interim` pass every standard run in all four apps.
  `composing` passes in Notes, Slack and the Claude Code input and fails in Notion.
- `floating_after_polish` changes the field least: one paste per sentence, no text replaced in the
  field, and two presses of Cmd+Z to undo two sentences in every app. It gives up [P3], since the
  words are in a window, not at the cursor, while the author speaks.
- `confirmed` and `interim` show words at the cursor. When polish changes the start of a sentence,
  that sentence and all text after it is deleted and typed again: about 0.5 to 0.7 s in three apps
  and 2.2 to 2.5 s in Notion, and longer the more text follows.
- `composing` replaces text in about 20 ms, but needs another input source than the author's Zhuyin,
  damages the text when the caret moves, and put nothing into Terminal with Secure Keyboard Entry
  on.
- Voice commands ([R13]) can read, select and replace nearby text with keys in all four apps.
  Replacing through the Accessibility API works only in Notes.

## What was run

| Item          | Value                                                                             |
| ------------- | --------------------------------------------------------------------------------- |
| Machine       | Mac mini, macOS 27.3.1                                                            |
| Prototype     | commit `3fae70c69756` for every counted run                                       |
| Apps          | Notes 4.13, Slack 4.53.304, Notion 7.48.0, VS Code 1.151.1; Terminal 2.15         |
| Counted runs  | 78 planned: 36 standard, 12 probe, 23 recorded-only, 3 with Zhuyin, 4 in Terminal |
| Attempts      | 80, in sessions `2026-12-29_1` to `_20`                                           |
| Fallback runs | none: T1's rule asked for none                                                    |

No speech model was used. Scripted text stands in for recognition and for polish, so nothing here
says how good recognition or polish is. Each run was made once, so a rare failure could have been
missed. Two kinds of stream were scripted: in `append_only` text is only added at the end; in
`revising` words not yet confirmed are later changed, dropped or added.

The pilot of 2026-12-28 (16 sessions) counts nowhere; what it found is in `checklist.md`.

## Apps tested and supported

A way is supported in an app when the final text is right, every word shows within 100 ms of being
sent, the clipboard is kept, and no text lands elsewhere. The result is the same for both kinds of
stream, `append_only` and `revising`:

| Way                     | Notes     | Slack     | Notion            | Claude Code input |
| ----------------------- | --------- | --------- | ----------------- | ----------------- |
| `floating_after_polish` | supported | supported | supported         | supported         |
| `confirmed`             | supported | supported | supported         | supported         |
| `interim`               | supported | supported | supported         | supported         |
| `composing`             | supported | supported | **not supported** | supported         |

`support.csv` has one row per standard run. Browsers, Mail, TextEdit and the VS Code editor were not
in these tests. Neither were the app versions and text settings the author uses on the MacBook Pro.

## Fields that fail

**Not expected: Notion with `composing`**, in both kinds of stream. When the polished first sentence
should replace the committed one, Notion puts it inside the old sentence, and the rest of the text
is scrambled. The pilot run did the same. `checklist.md` notes two more tries outside the pilot, one
with 200 ms between actions, with the same result; they are not in the records. Speed is therefore
probably not the cause, and the cause was not looked for further.

**Expected to fail, and did not: Terminal with Secure Keyboard Entry on.** `floating_after_polish`,
`confirmed` and `interim` put in the right text. This agrees with `survey.md` ("Secure event input
and what it blocks"), which found no source saying that it stops text sent by another app. It says
nothing about real password fields, which were not tested.

**`composing` in Terminal** put in nothing, in both attempts: the records hold no action and no
text. `checklist.md` notes that Terminal takes the input method and drops it within a few
milliseconds. Secure Keyboard Entry is the likely reason, but the run was not made with it off.
`other_runs.csv` says `failed_safely` `no` for it, because the author answered no to the batch
question. The author meant that no text appeared at all, so it did fail safely.

## How interim text is revised

| Way                     | Where words appear while the author speaks    | When recognition changes a word                      |
| ----------------------- | --------------------------------------------- | ---------------------------------------------------- |
| `floating_after_polish` | in the window, at once                        | the window changes; the field is not touched         |
| `confirmed`             | in the field, once confirmed                  | nothing to change: open words are not shown at all   |
| `interim`               | in the field, at once                         | the text from the first changed character is retyped |
| `composing`             | in the field, at once, underlined until final | the underlined text is set again                     |

- With `append_only` every complete word is confirmed at once, so `confirmed` and `interim` look
  nearly the same.
- With `revising`, `confirmed` shows words later. In the script, half of the words waited 1.5 s or
  more after they first appeared in their final spelling, and the longest 2.75 s. A real model has
  its own delays.

## How polished text replaces what is shown

| Way                     | What happens in the field                               | Notes     | Slack     | Notion      | Claude Code input |
| ----------------------- | ------------------------------------------------------- | --------- | --------- | ----------- | ----------------- |
| `floating_after_polish` | nothing to replace: the polished sentence is pasted     | -         | -         | -           | -                 |
| `confirmed`, `keys`     | deleted from the first changed character, then retyped  | 709 / 649 | 547 / 489 | 2377 / 2212 | 505 / 483         |
| `interim`, `keys`       | the same                                                | 712 / 714 | 571 / 541 | 2375 / 2472 | 529 / 524         |
| `composing`             | replaced; the open sentence is taken away and set again | 16 / 22   | 20 / 21   | wrong place | 28 / 20           |

The times are in ms, `append_only` / `revising`, for the first sentence, from the first action to
the last change read back. It is a hard case: polish drops the first word while the second sentence
is already being shown, so nearly everything is deleted and typed again. With `keys`, a change near
the end takes 83 to 135 ms, and 309 to 329 ms in Notion. Notion is slower because its keys are sent
20 ms apart instead of 3 ms; at 3 ms its caret overshot (pilot).

- With `ax`, in Notes only, the replacement is one call and takes about 1 ms.
- When polish comes later still, more text has to be typed again: see `slow_polish` in "The
  recorded-only streams".
- `floating_after_polish` puts nothing in the field until the polished sentence arrives. With polish
  off or not available, the sentence would be pasted with its final text instead.

## What it allows for [R13]

Voice commands do not exist yet. The probe tried three changes: one word before the dictated text,
two words there, and one word of the dictated sentence. All three gave the same result in each app:

| Route  | For the ways                                    | Notes                | Slack        | Notion       | Claude Code input |
| ------ | ----------------------------------------------- | -------------------- | ------------ | ------------ | ----------------- |
| `keys` | `floating_after_polish`, `confirmed`, `interim` | read, select, change | the same     | the same     | the same          |
| `ax`   | `floating_after_polish`, `confirmed`, `interim` | read, select, change | read, select | read, select | read, select      |
| `imk`  | `composing`                                     | read, change         | nothing      | nothing      | nothing           |

- In Slack, Notion and the Claude Code input, a change through `ax` reports success and changes
  nothing. An app that relies on that answer would lose the author's correction.
- `keys` walks to the word with the arrow keys, so it suits text near the caret. It reads by
  copying, so it uses the clipboard.
- Reading and selecting through `ax` and then typing over the selection was not tried as one route.
- With `composing`, a command that changes text outside Notes would have to use `keys`. That was not
  tried while the test input method was selected. An input method has no call to select text.

## What each way costs

### Permissions, input source and installation

| Way                     | Needs                                                                                              |
| ----------------------- | -------------------------------------------------------------------------------------------------- |
| `floating_after_polish` | Accessibility, per app; the clipboard; a window                                                    |
| `confirmed`, `interim`  | Accessibility, per app                                                                             |
| `composing`             | an input method, installed and enabled once in Input Sources; the test app also used Accessibility |

- `composing` has to be the selected input source while the author dictates, so Zhuyin is not active
  then. A background app cannot switch reliably: the app with focus often misses the change until it
  loses focus (T7).
- The other three ways leave the author's input source alone (see "Zhuyin" below).

### Side effects

Cmd+Z presses back to the text before dictation, for two sentences, `append_only` / `revising`:

| Way                     | Notes  | Slack       | Notion      | Claude Code input | Clipboard                         |
| ----------------------- | ------ | ----------- | ----------- | ----------------- | --------------------------------- |
| `floating_after_polish` | 2 / 2  | 2 / 2       | 2 / 2       | 2 / 2             | used, put back 500 ms after paste |
| `confirmed`, `keys`     | 4 / 4  | 11 / 16     | 15 / 18     | not reached       | not used                          |
| `interim`, `keys`       | 4 / 10 | 11 / 19     | 15 / 21     | not reached       | not used                          |
| `composing`             | 2 / 1  | not reached | not reached | not reached       | not used                          |

- "Not reached" means that the test's Cmd+Z presses did not bring the field back to the text it held
  before dictation.
- With `interim` and `revising`, undoing shows words that recognition had already taken back.
- The clipboard marker was kept in every run that sent text. A clipboard history tool may still
  record the pasted sentence.
- In the 34 standard runs that pass, nothing was left selected and the caret stood after the
  dictated text.
- No app's autocorrect changed a word, although Notes had automatic spelling correction on. Slack
  curls apostrophes in every way, and Notes curls typed ones; the pass conditions allow that.
- In Slack, Notion and the Claude Code input the app gives no place for the caret, so the window
  stood at a fixed place near the bottom of the screen. In Notes it stood at the caret.

### Latency

The longest time from sending a word (for the window, a sentence) to reading it in the field, in ms,
`append_only` / `revising`. The limit is 100 ms. Recognition and polish are not in it.

| Way                     | Notes   | Slack   | Notion     | Claude Code input |
| ----------------------- | ------- | ------- | ---------- | ----------------- |
| `floating_after_polish` | 31 / 47 | 33 / 28 | 37 / 27    | 20 / 20           |
| `confirmed`, `keys`     | 24 / 19 | 37 / 34 | 33 / 32    | 29 / 30           |
| `interim`, `keys`       | 29 / 28 | 33 / 35 | 34 / 33    | 29 / 29           |
| `composing`             | 26 / 30 | 23 / 24 | words lost | 30 / 22           |

## The recorded-only streams

These runs pass or fail nothing. They show what a way does in a case the author can meet.
`revising_fast` (updates 30 ms apart) was cut and not run, so nothing is known about fast bursts.

### `no_confirmed`: the model confirms nothing before the final result (Notes)

The final text is right in all four ways. `confirmed` shows nothing until the sentence ends, which
does not meet [R5].

### `slow_polish`: polish comes late, during the third sentence (Notes)

The final text is right in all four ways. With `keys`, replacing the first sentence takes 1151 ms
(`confirmed`) and 1182 ms (`interim`), because more text follows it.

### `caret_moved`: the caret moves while the author speaks (all four apps)

The caret goes five characters to the left during the second sentence. No way gives the right text.
`composing` was not tried in Notion.

| Way                     | Result                                                                                  |
| ----------------------- | --------------------------------------------------------------------------------------- |
| `floating_after_polish` | the second sentence is whole, but stands inside the last word of the first              |
| `confirmed`             | the second sentence is cut: the end of "morning" stands after "raining?"                |
| `interim`               | words out of order: "if raining? it's"                                                  |
| `composing`             | the first sentence loses its end, the second gets stray letters and a control character |

The first three ways give the same text in every app. `composing` damages the text in Notes, Slack
and the Claude Code input alike, but not by the same characters in Notes as in the other two.

The prototype moves the caret with arrow keys. A mouse click may act differently, above all for
`composing`, where the control character probably comes from an arrow key.

## Zhuyin

With the author's Zhuyin input method active in Notes, `floating_after_polish`, `confirmed` and
`interim` give the right text, and the author saw no Zhuyin symbols. It was not tried in the other
apps.

## `keys` against `ax` in Notes

Both methods pass every standard run of `confirmed` and `interim` in Notes. Latency is about the
same (at most 29 ms for either). The difference is in replacing text: about 1 ms with `ax`,
against 649 to 714 ms with `keys` in the hard case above. `ax` cannot be used in the other three
apps, where it changes nothing.

## Attempts

Every planned run was made once, except two:

- `notes__std__probe__imk__probe`: the first attempt is `invalid` (the input method was switched too
  late); the second counts.
- `terminal__secure__composing__imk__revising`: repeated to make the author's answer clear. Both
  attempts gave the same result.

## Changes to the plan

T1 was fixed on 2026-12-15 (`bd7d3c4`). Changes after that:

| Date       | Commit    | Change                                                                                               | Reason                                                                                      |
| ---------- | --------- | ---------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| 2026-12-17 | `e6c98b0` | more causes make a run `invalid`; Terminal runs are only recorded                                    | an unfinished run is not a result; Terminal was expected to fail                            |
| 2026-12-27 | `9f0d98f` | latency starts at a word's first key event; a word is one event                                      | dictated text comes in words, not in letters                                                |
| 2026-12-27 | `4093c57` | `floating_at_final` and `confirmed_with_window` are not in these tests                               | after watching them, the author found that the text in the window and in the field disagree |
| 2026-12-28 | `62ef435` | the tests run on the Mac mini, not the MacBook Pro; Slack's field may be a direct message to oneself | same chip and macOS; a problem can be fixed at once                                         |
| 2026-12-29 | `b93153a` | recorded-only, Zhuyin and Terminal runs cut from 57 to 30                                            | unlikely cases, or cases already decided by the standard runs                               |

All were made before the first counted run they affect. `floating_at_final` and
`confirmed_with_window` have smoke runs only (`smoke/`), so nothing is said about them here.
