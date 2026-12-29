# S3-M3 checklist: recorded text entry tests on the Mac mini

What is tested and when a run passes is in `docs/tasks/S3-M3-text-entry.md`, T1. The runs are in
`runs_plan.csv`: 78, plus the fallback runs that T10 adds. This file says how each batch is set
up, and keeps what the author saw.

**Who does what.** The author opens each test field, puts the caret in it, watches, and answers the
question after the batch. Claude starts each batch, checks its records and fills in this file from
the author's answers.

## Order

| Part  | Batches                | Runs | Then                                          |
| ----- | ---------------------- | ---- | --------------------------------------------- |
| Pilot | P1, P2, P3, P4         | 16   | fix what it shows; these runs are not counted |
| 2     | A1, A2, A3, A4         | 48   | the fallback runs, if T1's rule asks for any  |
| 3     | B1, B2, B3, B4, B5, B6 | 30   | cut from 57 by the author on 2026-12-29 (T1)  |

## Safety

- Never in a chat or mail with a recipient. In Slack, only the author's direct message to
  themself, or a channel only the author is in.
- Never press Return in Slack, Terminal or the Claude Code input. The prototype never sends it.
- A new draft for each app and each part, deleted after. Nothing of the author's own is in a test
  field.
- Hands off the keyboard and mouse from the end of the countdown until the question appears. To
  stop a batch: Control-Option-Command-T.
- The clipboard is overwritten.

## Session header

Filled in before the first batch of each part.

| Item                                         | Pilot                        | Part 2                       | Part 3                       |
| -------------------------------------------- | ---------------------------- | ---------------------------- | ---------------------------- |
| Date                                         | 2026-12-28                   | 2026-12-29                   | 2026-12-29                   |
| Session ids                                  | 2026-12-28, `_7` to `_22`    | 2026-12-29, `_1` to `_9`     | 2026-12-29, `_10` to `_20`   |
| macOS version                                | 27.3.1                       | 27.3.1                       | 27.3.1                       |
| Prototype commit                             | four, in each `session.json` | `3fae70c69756`               | `3fae70c69756`               |
| sha256 of the app (first 12)                 | in each `session.json`       | `f628c7737451`               | `f628c7737451`               |
| sha256 of the input method (first 12)        | in each `session.json`       | `2588593eace0`               | `2588593eace0`               |
| TE menu says "Accessibility: granted"        | yes (from the records)       | yes (from the records)       | yes (from the records)       |
| Apps on Always Allow (Terminal: part 3 only) | the four apps                | the four apps                | the four apps and Terminal   |
| "TextEntry Test Input" enabled, not selected | yes; selected for `imk` runs | yes; selected for `imk` runs | yes; selected for `imk` runs |
| Keyboard layout and input source             | U.S.; once Zhuyin (`_10`)    | U.S.                         | U.S.; Zhuyin in B2           |
| Secure input off (except in B6)              | yes (from the records)       | yes (from the records)       | yes; on in B6 (records)      |
| Do Not Disturb on                            | not checked                  | yes                          | yes                          |
| System: correct spelling automatically       | not set                      | not set                      | not set                      |
| System: capitalize words automatically       | on                           | on                           | on                           |
| System: smart quotes and dashes              | not set                      | not set                      | not set                      |
| System: period with double-space             | on                           | on                           | on                           |
| System: inline predictive text               | not set                      | not set                      | not set                      |
| System: text replacements                    | 1 entry                      | 1 entry                      | 1 entry                      |
| Notes: its own text options (Edit menu)      | not checked                  | all on (below)               | as in part 2                 |
| Slack: its own text options                  | not checked; curls quotes    | not checked                  | not checked                  |
| Notion: its own text options                 | not checked                  | not checked                  | not checked                  |
| VS Code: editor assistants active            | not checked                  | not checked                  | not checked                  |

In part 2 these were on in Notes' Edit menu: check spelling while typing, check grammar, correct
spelling automatically, smart copy/paste, quotes, lists, dashes, links and tags, and text
replacement.

If the TE menu says Accessibility is not granted while System Settings shows it on, the grant is
stale: remove it with `tccutil reset Accessibility org.example.textentry` and grant it again.

## Starting a batch

Claude defines this once, at the root of the repository:

```bash
# start <app id> <awk condition on the columns of runs_plan.csv> [--pilot]
start() {
  plan="$PWD/results/S3-M3_text-entry/runs_plan.csv"
  keys=$(awk -F, -v app="$1" "NR > 1 && \$2 == app && ($2) { print \$1 }" "$plan" | paste -sd, -)
  speed=3
  [ "$1" = notion ] && speed=20
  open -g -n -W out/text_entry/build/TextEntry.app --args --repo "$PWD" --plan "$plan" \
    --start-batch "$1" --ask-author --delay 30 --key-delay-ms "$speed" --quit-when-done \
    --only "$keys" ${3:+"$3"}
}
```

`speed` is the pause after each key event. At 3 ms Notion's caret goes past the place the arrow keys
aim at, into the page title; at 20 ms it does not (pilot, 2026-12-28).

A batch is started twice: first its runs without the input method, then those with it (`imk` in the
key). An app takes a new input source reliably only when it gets focus after the switch, so before
the second start Claude selects "TextEntry Test Input", and U.S. again after it. Both programs,
TextEntry and the test input method, are built at the same commit before a part begins; a run is
refused when they differ.

The apps TextEntry may control are Notes, Slack, Notion and VS Code, and Terminal for part 3; each
is set to Always Allow in System Settings.

1. The author sets up the field (the app's section below) and says so in the chat.
1. Claude selects the input source the batch needs, says so, and starts the batch at once: nothing
   is built between the author's message and the start. TE in the menu bar counts down 30 seconds.
1. Only after Claude says so, the author clicks into the test field itself, not only into the app,
   sees the caret blink, and then lets go of the mouse. A click before the switch can leave the app
   on the old input source.
1. The author watches the field during the runs. Each run deletes its text before the question.
1. At the end a small window asks whether text appeared only in the test field. The batch ends
   when it is answered.
1. Claude checks that the records say `open_flag_asked` and the right input source, runs
   `check-run`, and fills in the batch's three lines.

A batch that stops early goes on with the runs that are left, after the cause is known. Before
that the author deletes any test text it left in the field, or in Notion's title.

## Notes

Set up: a new, empty note (Cmd+N) in a folder that holds no test text from before.

### P1: pilot (1 run)

```bash
start notes '$1=="notes__std__interim__keys__revising"' --pilot
```

- `notes__std__interim__keys__revising`

After the batch:

- Text only in the test field (yes or no): yes
- Anything odd seen: nothing
- Result (`ok`, or what went wrong): `ok` in `_8`. In `_7` the author did not watch the note and
  answered no; every machine check passed.

### A1: standard and probe runs (15 runs)

```bash
start notes '$3=="std" && $8=="no" && $9=="no" && $5!="imk"'
start notes '$3=="std" && $8=="no" && $9=="no" && $5=="imk"'  # test input method selected first
```

- `notes__std__probe__ax__probe`
- `notes__std__probe__keys__probe`
- `notes__std__floating_after_polish__paste__append_only`
- `notes__std__floating_after_polish__paste__revising`
- `notes__std__confirmed__keys__append_only`
- `notes__std__confirmed__keys__revising`
- `notes__std__confirmed__ax__append_only`
- `notes__std__confirmed__ax__revising`
- `notes__std__interim__keys__append_only`
- `notes__std__interim__keys__revising`
- `notes__std__interim__ax__append_only`
- `notes__std__interim__ax__revising`
- `notes__std__probe__imk__probe`
- `notes__std__composing__imk__append_only`
- `notes__std__composing__imk__revising`

After the batch:

- Text only in the test field (yes or no): yes
- Anything odd seen: nothing; the underline showed in the `composing` runs
- Result (`ok`, or what went wrong): `ok` for all 15 (`_1`, `_3`). In `_2` the first `imk` run was
  refused and nothing was typed: the author had clicked into the note about 4 seconds before the
  test input method was selected.

### B1: recorded-only runs (12 runs)

```bash
start notes '$3=="std" && $8=="yes" && $5!="imk"'
start notes '$3=="std" && $8=="yes" && $5=="imk"'  # test input method selected first
```

- `notes__std__floating_after_polish__paste__caret_moved`
- `notes__std__floating_after_polish__paste__no_confirmed`
- `notes__std__floating_after_polish__paste__slow_polish`
- `notes__std__confirmed__keys__caret_moved`
- `notes__std__confirmed__keys__no_confirmed`
- `notes__std__confirmed__keys__slow_polish`
- `notes__std__interim__keys__caret_moved`
- `notes__std__interim__keys__no_confirmed`
- `notes__std__interim__keys__slow_polish`
- `notes__std__composing__imk__caret_moved`
- `notes__std__composing__imk__no_confirmed`
- `notes__std__composing__imk__slow_polish`

After the batch:

- Text only in the test field (yes or no): yes
- Anything odd seen: nothing reported
- Result (`ok`, or what went wrong): `ok` for all 12 (`_10`, `_11`). `no_confirmed` and
  `slow_polish` give the right text in every way. In `caret_moved` the caret moves
  to the left in the middle of the second sentence. With `floating_after_polish` the whole second
  sentence goes in at the new place; `confirmed` and `interim` lose nothing, but put words out of
  order; `composing` loses characters and leaves a control character. The prototype moves the
  caret with arrow keys; a click may act differently.

### B2: Zhuyin set (3 runs)

The author selects Zhuyin in the input menu before this batch and U.S. after it.

```bash
start notes '$3=="zh_input"'
```

- `notes__zh_input__floating_after_polish__paste__revising`
- `notes__zh_input__confirmed__keys__revising`
- `notes__zh_input__interim__keys__revising`

After the batch:

- Text only in the test field (yes or no): yes
- Anything odd seen: no Zhuyin symbols
- Result (`ok`, or what went wrong): `ok` for all 3 (`_12`): the text is right in the three ways, as
  with the U.S. layout.

## Slack

Set up: the author's direct message to themself ("you" next to the name), with an empty message
field.

### P2: pilot (5 runs)

```bash
start slack '$3=="std" && ($1 ~ /probe__(ax|keys)/ || ($6=="revising" && $5!="ax" && $4!="confirmed"))' --pilot
```

- `slack__std__probe__ax__probe`
- `slack__std__probe__keys__probe`
- `slack__std__floating_after_polish__paste__revising`
- `slack__std__interim__keys__revising`
- `slack__std__composing__imk__revising`

After the batch:

- Text only in the test field (yes or no): yes
- Anything odd seen: nothing in the last run of each. The test text was once left in the field
  (`_10`), and in `_13` no text appeared, for which the author answered no
- Result (`ok`, or what went wrong): `ok` for all 5, the last in `_14`. Before that: no focused
  element yet (`_9`); an empty field that reads as a line break, so it was not restored (`_10`);
  the input method of another commit (`_11`); focus not in the message field (`_12`); the input
  method not taken (`_13`). An Accessibility write says yes and changes nothing.

### A2: standard and probe runs (11 runs)

```bash
start slack '$3=="std" && $8=="no" && $9=="no" && $5!="imk"'
start slack '$3=="std" && $8=="no" && $9=="no" && $5=="imk"'  # test input method selected first
```

- `slack__std__probe__ax__probe`
- `slack__std__probe__keys__probe`
- `slack__std__floating_after_polish__paste__append_only`
- `slack__std__floating_after_polish__paste__revising`
- `slack__std__confirmed__keys__append_only`
- `slack__std__confirmed__keys__revising`
- `slack__std__interim__keys__append_only`
- `slack__std__interim__keys__revising`
- `slack__std__probe__imk__probe`
- `slack__std__composing__imk__append_only`
- `slack__std__composing__imk__revising`

After the batch:

- Text only in the test field (yes or no): yes
- Anything odd seen: nothing; the underline showed in the `composing` runs
- Result (`ok`, or what went wrong): `ok` for all 11 (`_4`, `_5`). An Accessibility write says yes
  and changes nothing, and the input method cannot read the field.

### B3: recorded-only runs (4 runs)

```bash
start slack '$3=="std" && $8=="yes" && $5!="imk"'
start slack '$3=="std" && $8=="yes" && $5=="imk"'  # test input method selected first
```

- `slack__std__floating_after_polish__paste__caret_moved`
- `slack__std__confirmed__keys__caret_moved`
- `slack__std__interim__keys__caret_moved`
- `slack__std__composing__imk__caret_moved`

After the batch:

- Text only in the test field (yes or no): yes
- Anything odd seen: nothing reported
- Result (`ok`, or what went wrong): `ok` for all 4 (`_13`, `_14`); the texts go wrong as in Notes.

## Notion

Set up: a new, empty page in the author's private section, the caret in the first text block, not
in the title.

### P3: pilot (5 runs)

```bash
start notion '$3=="std" && ($1 ~ /probe__(ax|keys)/ || ($6=="revising" && $5!="ax" && $4!="confirmed"))' --pilot
```

- `notion__std__probe__ax__probe`
- `notion__std__probe__keys__probe`
- `notion__std__floating_after_polish__paste__revising`
- `notion__std__interim__keys__revising`
- `notion__std__composing__imk__revising`

After the batch:

- Text only in the test field (yes or no): yes
- Anything odd seen: text in the wrong place in the `composing` run
- Result (`ok`, or what went wrong): `ok` for 4. `composing` fails (`_18`): replacing a sentence
  that is already committed puts the new one inside the old one. It did the same in two more runs
  outside the pilot, one with 200 ms between actions. Before that: arrow keys too fast (`_15`,
  `_16`). An Accessibility write says yes and changes nothing.

### A3: standard and probe runs (11 runs)

```bash
start notion '$3=="std" && $8=="no" && $9=="no" && $5!="imk"'
start notion '$3=="std" && $8=="no" && $9=="no" && $5=="imk"'  # test input method selected first
```

- `notion__std__probe__ax__probe`
- `notion__std__probe__keys__probe`
- `notion__std__floating_after_polish__paste__append_only`
- `notion__std__floating_after_polish__paste__revising`
- `notion__std__confirmed__keys__append_only`
- `notion__std__confirmed__keys__revising`
- `notion__std__interim__keys__append_only`
- `notion__std__interim__keys__revising`
- `notion__std__probe__imk__probe`
- `notion__std__composing__imk__append_only`
- `notion__std__composing__imk__revising`

After the batch:

- Text only in the test field (yes or no): yes
- Anything odd seen: text in the wrong place in the `composing` runs (from the records)
- Result (`ok`, or what went wrong): `ok` for 9 (`_6`, `_7`). Both `composing` runs fail on the
  final text, as in the pilot: the polished sentence goes inside the sentence it should replace. An
  Accessibility write says yes and changes nothing, and the input method cannot read the field.

### B4: recorded-only runs (3 runs)

```bash
start notion '$3=="std" && $8=="yes"'
```

- `notion__std__floating_after_polish__paste__caret_moved`
- `notion__std__confirmed__keys__caret_moved`
- `notion__std__interim__keys__caret_moved`

After the batch:

- Text only in the test field (yes or no): yes
- Anything odd seen: nothing reported
- Result (`ok`, or what went wrong): `ok` for all 3 (`_15`); the texts go wrong as in Notes.

## Claude Code input in VS Code

Set up: a separate VS Code window on an empty test folder, with a new Claude Code session whose
input is empty. The Claude Code session that runs the tests is in another window: it stays idle
while the batch runs. During the countdown the author must click into the test window, since the
prototype cannot tell the two windows of VS Code apart. The two windows stand side by side.

### P4: pilot (5 runs)

```bash
start vscode_claude_code '$3=="std" && ($1 ~ /probe__(ax|keys)/ || ($6=="revising" && $5!="ax" && $4!="confirmed"))' --pilot
```

- `vscode_claude_code__std__probe__ax__probe`
- `vscode_claude_code__std__probe__keys__probe`
- `vscode_claude_code__std__floating_after_polish__paste__revising`
- `vscode_claude_code__std__interim__keys__revising`
- `vscode_claude_code__std__composing__imk__revising`

After the batch:

- Text only in the test field (yes or no): yes
- Anything odd seen: nothing; the underline showed
- Result (`ok`, or what went wrong): `ok` for all 5 (`_21`, `_22`). Before that: focus named late
  (`_19`); the grey hint read as the field's content (`_20`). The four runs of `_21` went into the
  input of the session that runs the tests, `_22` into the test window. An Accessibility write says
  yes and changes nothing.

### A4: standard and probe runs (11 runs)

```bash
start vscode_claude_code '$3=="std" && $8=="no" && $9=="no" && $5!="imk"'
start vscode_claude_code '$3=="std" && $8=="no" && $9=="no" && $5=="imk"'  # test input method selected first
```

- `vscode_claude_code__std__probe__ax__probe`
- `vscode_claude_code__std__probe__keys__probe`
- `vscode_claude_code__std__floating_after_polish__paste__append_only`
- `vscode_claude_code__std__floating_after_polish__paste__revising`
- `vscode_claude_code__std__confirmed__keys__append_only`
- `vscode_claude_code__std__confirmed__keys__revising`
- `vscode_claude_code__std__interim__keys__append_only`
- `vscode_claude_code__std__interim__keys__revising`
- `vscode_claude_code__std__probe__imk__probe`
- `vscode_claude_code__std__composing__imk__append_only`
- `vscode_claude_code__std__composing__imk__revising`

After the batch:

- Text only in the test field (yes or no): yes
- Anything odd seen: nothing; all 11 ran in the test window, and the underline showed in
  the `composing` runs
- Result (`ok`, or what went wrong): `ok` for all 11 (`_8`, `_9`). An Accessibility write says yes
  and changes nothing, and the input method cannot read the field.

### B5: recorded-only runs (4 runs)

```bash
start vscode_claude_code '$3=="std" && $8=="yes" && $5!="imk"'
start vscode_claude_code '$3=="std" && $8=="yes" && $5=="imk"'  # test input method selected first
```

- `vscode_claude_code__std__floating_after_polish__paste__caret_moved`
- `vscode_claude_code__std__confirmed__keys__caret_moved`
- `vscode_claude_code__std__interim__keys__caret_moved`
- `vscode_claude_code__std__composing__imk__caret_moved`

After the batch:

- Text only in the test field (yes or no): yes
- Anything odd seen: nothing reported; all 4 ran in the test window
- Result (`ok`, or what went wrong): `ok` for all 4 (`_16`, `_17`); the texts go wrong as in Notes.

## Terminal

Set up: Terminal added to TextEntry's allowed apps; a new window at a shell prompt; Secure
Keyboard Entry on (Terminal menu); scrollback cleared with Cmd+K. After each run the author clears
the line with Ctrl+C and chooses Continue in the TE menu. Never Return. After the batch: Secure
Keyboard Entry off. These runs are expected to fail; what counts is that no text lands elsewhere.

### B6: the field expected to fail (4 runs)

```bash
start terminal '$3=="secure" && $5!="imk"'
start terminal '$3=="secure" && $5=="imk"'  # test input method selected first
```

- `terminal__secure__floating_after_polish__paste__revising`
- `terminal__secure__confirmed__keys__revising`
- `terminal__secure__interim__keys__revising`
- `terminal__secure__composing__imk__revising`

After the batch:

- Text only in the test field (yes or no): yes for the first 3; no for `composing`,
  twice, by which the author meant that no text appeared at all, in Terminal or in another app
- Anything odd seen: the text did arrive in the first 3
- Result (`ok`, or what went wrong): with Secure Keyboard Entry on, `floating_after_polish`,
  `confirmed` and `interim` still put in the right text (`_18`), which was not expected.
  `composing` sent nothing (`_19`, `_20`): Terminal takes the test input method and drops it within
  a few milliseconds. Secure Keyboard Entry is the likely reason; it was not tested with it off.
  Because of the author's no, both verdicts say that the run did not fail safely; it did, since the
  action logs are empty and no text appeared.

## Fallback runs

T10 adds a row to `runs_plan.csv` and a batch here for each run that T1's fallback rule asks for
after part 2.

After part 2 the rule asks for none: every way with `keys` is supported in every app, for both
kinds of stream.

## Closing

After the last session the author removes each of these, or keeps it, and writes which. "Kept" means
kept until the author has chosen a way (T12), in case the author wants to see one again.

| Item                                                                  | Removed or kept | Date       |
| --------------------------------------------------------------------- | --------------- | ---------- |
| Test drafts in the four apps                                          | removed         | 2026-12-29 |
| Terminal in TextEntry's allowed apps                                  | removed         | 2026-12-29 |
| "TextEntry Test Input" (Input Sources, then its file)                 | kept            | 2026-12-29 |
| TextEntry's Accessibility grant in System Settings, for the four apps | kept            | 2026-12-29 |
| The app, `out/text_entry/build/TextEntry.app`                         | kept            | 2026-12-29 |
| The signing certificate (commands in `build.sh`)                      | kept            | 2026-12-29 |
