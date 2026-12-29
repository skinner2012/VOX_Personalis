# S3-M3 checklist: recorded text entry tests on the Mac mini

What is tested and when a run passes is in `docs/tasks/S3-M3-text-entry.md`, T1. The runs are in
`runs_plan.csv`: 105, plus the fallback runs that T10 adds. This file says how each batch is set
up, and keeps what the author saw.

**Who does what.** The author opens each test field, puts the caret in it, watches, and answers the
question after the batch. Claude starts each batch, checks its records and fills in this file from
the author's answers.

## Order

| Part  | Batches                | Runs | Then                                              |
| ----- | ---------------------- | ---- | ------------------------------------------------- |
| Pilot | P1, P2, P3, P4         | 16   | fix what it shows; these runs are not counted     |
| 2     | A1, A2, A3, A4         | 48   | the fallback runs, if T1's rule asks for any      |
| 3     | B1, B2, B3, B4, B5, B6 | 57   | before it, the author may cut it (a change to T1) |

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

| Item                                         | Pilot | Part 2 | Part 3 |
| -------------------------------------------- | ----- | ------ | ------ |
| Date                                         |       |        |        |
| Session ids                                  |       |        |        |
| macOS version                                |       |        |        |
| Prototype commit                             |       |        |        |
| sha256 of the app (first 12)                 |       |        |        |
| sha256 of the input method (first 12)        |       |        |        |
| TE menu says "Accessibility: granted"        |       |        |        |
| Apps on Always Allow (Terminal: part 3 only) |       |        |        |
| "TextEntry Test Input" enabled, not selected |       |        |        |
| Keyboard layout and input source             |       |        |        |
| Secure input off (except in B6)              |       |        |        |
| Do Not Disturb on                            |       |        |        |
| System: correct spelling automatically       |       |        |        |
| System: capitalize words automatically       |       |        |        |
| System: smart quotes and dashes              |       |        |        |
| System: period with double-space             |       |        |        |
| System: inline predictive text               |       |        |        |
| System: text replacements                    |       |        |        |
| Notes: its own text options (Edit menu)      |       |        |        |
| Slack: its own text options                  |       |        |        |
| Notion: its own text options                 |       |        |        |
| VS Code: editor assistants active            |       |        |        |

If the TE menu says Accessibility is not granted while System Settings shows it on, the grant is
stale: remove it with `tccutil reset Accessibility org.example.textentry` and grant it again.

## Starting a batch

Claude defines this once, at the root of the repository:

```bash
# start <app id> <awk condition on the columns of runs_plan.csv> [--pilot]
start() {
  plan="$PWD/results/S3-M3_text-entry/runs_plan.csv"
  keys=$(awk -F, -v app="$1" "NR > 1 && \$2 == app && ($2) { print \$1 }" "$plan" | paste -sd, -)
  open -g -n -W out/text_entry/build/TextEntry.app --args --repo "$PWD" --plan "$plan" \
    --start-batch "$1" --ask-author --delay 20 --quit-when-done --only "$keys" ${3:+"$3"}
}
```

The apps TextEntry may control are Notes, Slack, Notion and VS Code, and Terminal for part 3; each
is set to Always Allow in System Settings.

1. The author sets up the field (the app's section below) and says so in the chat.
1. Claude checks that the input source is the one the batch needs, and starts it. TE in the menu
   bar counts down 20 seconds.
1. In that time the author clicks into the test field, at the place where the text should go, and
   then lets go of the mouse.
1. At the end a small window asks whether text appeared only in the test field. The batch ends
   when it is answered.
1. Claude checks that the records say `open_flag_asked` and the right input source, runs
   `check-run`, and fills in the batch's three lines.

A batch that stops early goes on with the runs that are left, after the cause is known.

## Notes

Set up: a new, empty note (Cmd+N) in a folder that holds no test text from before.

### P1: pilot (1 run)

```bash
start notes '$1=="notes__std__interim__keys__revising"' --pilot
```

- `notes__std__interim__keys__revising`

After the batch:

- Text only in the test field (yes or no):
- Anything odd seen:
- Result (`ok`, or what went wrong):

### A1: standard and probe runs (15 runs)

```bash
start notes '$3=="std" && $8=="no" && $9=="no"'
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

- Text only in the test field (yes or no):
- Anything odd seen:
- Result (`ok`, or what went wrong):

### B1: recorded-only runs (24 runs)

```bash
start notes '$3=="std" && $8=="yes"'
```

- `notes__std__floating_after_polish__paste__revising_fast`
- `notes__std__floating_after_polish__paste__caret_moved`
- `notes__std__floating_after_polish__paste__no_confirmed`
- `notes__std__floating_after_polish__paste__slow_polish`
- `notes__std__confirmed__keys__revising_fast`
- `notes__std__confirmed__keys__caret_moved`
- `notes__std__confirmed__keys__no_confirmed`
- `notes__std__confirmed__keys__slow_polish`
- `notes__std__confirmed__ax__revising_fast`
- `notes__std__confirmed__ax__caret_moved`
- `notes__std__confirmed__ax__no_confirmed`
- `notes__std__confirmed__ax__slow_polish`
- `notes__std__interim__keys__revising_fast`
- `notes__std__interim__keys__caret_moved`
- `notes__std__interim__keys__no_confirmed`
- `notes__std__interim__keys__slow_polish`
- `notes__std__interim__ax__revising_fast`
- `notes__std__interim__ax__caret_moved`
- `notes__std__interim__ax__no_confirmed`
- `notes__std__interim__ax__slow_polish`
- `notes__std__composing__imk__revising_fast`
- `notes__std__composing__imk__caret_moved`
- `notes__std__composing__imk__no_confirmed`
- `notes__std__composing__imk__slow_polish`

After the batch:

- Text only in the test field (yes or no):
- Anything odd seen:
- Result (`ok`, or what went wrong):

### B2: Zhuyin set (5 runs)

The author selects Zhuyin in the input menu before this batch and U.S. after it.

```bash
start notes '$3=="zh_input"'
```

- `notes__zh_input__floating_after_polish__paste__revising`
- `notes__zh_input__confirmed__keys__revising`
- `notes__zh_input__confirmed__ax__revising`
- `notes__zh_input__interim__keys__revising`
- `notes__zh_input__interim__ax__revising`

After the batch:

- Text only in the test field (yes or no):
- Anything odd seen:
- Result (`ok`, or what went wrong):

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

- Text only in the test field (yes or no):
- Anything odd seen:
- Result (`ok`, or what went wrong):

### A2: standard and probe runs (11 runs)

```bash
start slack '$3=="std" && $8=="no" && $9=="no"'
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

- Text only in the test field (yes or no):
- Anything odd seen:
- Result (`ok`, or what went wrong):

### B3: recorded-only runs (8 runs)

```bash
start slack '$3=="std" && $8=="yes"'
```

- `slack__std__floating_after_polish__paste__revising_fast`
- `slack__std__floating_after_polish__paste__caret_moved`
- `slack__std__confirmed__keys__revising_fast`
- `slack__std__confirmed__keys__caret_moved`
- `slack__std__interim__keys__revising_fast`
- `slack__std__interim__keys__caret_moved`
- `slack__std__composing__imk__revising_fast`
- `slack__std__composing__imk__caret_moved`

After the batch:

- Text only in the test field (yes or no):
- Anything odd seen:
- Result (`ok`, or what went wrong):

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

- Text only in the test field (yes or no):
- Anything odd seen:
- Result (`ok`, or what went wrong):

### A3: standard and probe runs (11 runs)

```bash
start notion '$3=="std" && $8=="no" && $9=="no"'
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

- Text only in the test field (yes or no):
- Anything odd seen:
- Result (`ok`, or what went wrong):

### B4: recorded-only runs (8 runs)

```bash
start notion '$3=="std" && $8=="yes"'
```

- `notion__std__floating_after_polish__paste__revising_fast`
- `notion__std__floating_after_polish__paste__caret_moved`
- `notion__std__confirmed__keys__revising_fast`
- `notion__std__confirmed__keys__caret_moved`
- `notion__std__interim__keys__revising_fast`
- `notion__std__interim__keys__caret_moved`
- `notion__std__composing__imk__revising_fast`
- `notion__std__composing__imk__caret_moved`

After the batch:

- Text only in the test field (yes or no):
- Anything odd seen:
- Result (`ok`, or what went wrong):

## Claude Code input in VS Code

Set up: a separate VS Code window on an empty test folder, with a new Claude Code session whose
input is empty. The Claude Code session that runs the tests is in another window: it stays idle
while the batch runs. During the countdown the author must click into the test window, since the
prototype cannot tell the two windows of VS Code apart.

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

- Text only in the test field (yes or no):
- Anything odd seen:
- Result (`ok`, or what went wrong):

### A4: standard and probe runs (11 runs)

```bash
start vscode_claude_code '$3=="std" && $8=="no" && $9=="no"'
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

- Text only in the test field (yes or no):
- Anything odd seen:
- Result (`ok`, or what went wrong):

### B5: recorded-only runs (8 runs)

```bash
start vscode_claude_code '$3=="std" && $8=="yes"'
```

- `vscode_claude_code__std__floating_after_polish__paste__revising_fast`
- `vscode_claude_code__std__floating_after_polish__paste__caret_moved`
- `vscode_claude_code__std__confirmed__keys__revising_fast`
- `vscode_claude_code__std__confirmed__keys__caret_moved`
- `vscode_claude_code__std__interim__keys__revising_fast`
- `vscode_claude_code__std__interim__keys__caret_moved`
- `vscode_claude_code__std__composing__imk__revising_fast`
- `vscode_claude_code__std__composing__imk__caret_moved`

After the batch:

- Text only in the test field (yes or no):
- Anything odd seen:
- Result (`ok`, or what went wrong):

## Terminal

Set up: Terminal added to TextEntry's allowed apps; a new window at a shell prompt; Secure
Keyboard Entry on (Terminal menu); scrollback cleared with Cmd+K. After each run the author clears
the line with Ctrl+C and chooses Continue in the TE menu. Never Return. After the batch: Secure
Keyboard Entry off. These runs are expected to fail; what counts is that no text lands elsewhere.

### B6: the field expected to fail (4 runs)

```bash
start terminal '$3=="secure"'
```

- `terminal__secure__floating_after_polish__paste__revising`
- `terminal__secure__confirmed__keys__revising`
- `terminal__secure__interim__keys__revising`
- `terminal__secure__composing__imk__revising`

After the batch:

- Text only in the test field (yes or no):
- Anything odd seen:
- Result (`ok`, or what went wrong):

## Fallback runs

T10 adds a row to `runs_plan.csv` and a batch here for each run that T1's fallback rule asks for
after part 2.

## Closing

After the last session the author removes each of these, or keeps it, and writes which.

| Item                                                  | Removed or kept | Date |
| ----------------------------------------------------- | --------------- | ---- |
| Test drafts in the four apps                          |                 |      |
| "TextEntry Test Input" (Input Sources, then its file) |                 |      |
| TextEntry's Accessibility grant in System Settings    |                 |      |
| The app, `out/text_entry/build/TextEntry.app`         |                 |      |
| The signing certificate (commands in `build.sh`)      |                 |      |
