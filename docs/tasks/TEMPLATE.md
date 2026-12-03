# Ticket file template

One file per milestone, `docs/tasks/S<x>-M<n>-<short-name>.md`, written when the milestone
is about to start. Tickets are cut from the milestone's bullets in the stage's spec,
`specs/S<x>-<name>.md` (written `S<x>-<name>.md` below; for Stage 3 it is
`specs/S3-personal-voice-dictation.md`). `S<x>-<name>.md` wins where it and a ticket
disagree. This applies from Stage 3 on; Stages 1 and 2 are not changed.

## File layout

```markdown
# S<x>-M<n> — <milestone title as in S<x>-<name>.md>

## Goal & exit criterion

See `S<x>-<name>.md`, Milestones, S<x>-M<n>.

**Exit criterion:** <the milestone's "Done when" line from S<x>-<name>.md, verbatim; the one line that is copied.>

- **Real:** <what this milestone actually delivers, one line.>
- **Absent:** <what it deliberately does not touch, one line; name the milestone that does.>

## How to use these tickets

<One paragraph: the dependency order (which tickets are parallel, which are sequential), and "one ticket, one commit".>

## Tickets

### T1 — <title>
- **Status:** todo | done <hash> | blocked
- **Produces:** <the artifact: files, modules, data, a decision written down>
- **Consumes:** <inputs from earlier tickets or milestones; omit if none>
- **Detail:**
  - <only what S<x>-<name>.md does not say: module boundary, file names, how to test>
  - <cite rules as [R6]; never restate them>
- **Acceptance:** <an observable check: a command, a test, a file that exists with a stated property>
- **Out of scope:** <what this ticket must not touch, even though it is nearby>
- **Depends on:** <T-ids in this file, or S<x>-M<n> for a finished milestone; "—" if none>

## Open questions for the author

<Filled by the ticket writer or an implementer when S<x>-<name>.md is ambiguous or wrong; empty otherwise.>

## Audit findings

<One line per finding: ticket, finding, fixed <hash> | deferred by author <date>.>
```

## Field rules

- **Produces** names the artifact, not the activity. "Loader in `scripts/<module>/load.py`
  that returns typed entries", not "work on the loader".
- **Detail** adds only what `S<x>-<name>.md` leaves open. If a bullet could be replaced by
  a rule id, replace it.
- **Acceptance** is something a second agent can run or look at and get yes or no. Program
  logic is checked with a test or a command on a small fixed input. A ticket whose job is
  a run (an evaluation, a training run, a recording batch, a hand review) is accepted by
  the record it leaves behind in `results/S<x>-M<n>_<short-name>/`, or in a shared log the
  spec names, not by the result's quality. A ticket that ends in a decision is accepted by
  the decision written down where Produces says: in `docs/DECISIONS.md`, or, when the spec
  has the decision written in the ticket (a pass condition, a stopping rule), in the
  ticket file.
- **Out of scope** is mandatory. It is the line that keeps one ticket at one commit. Write
  what a diligent implementer would be tempted to do next and say no.
- **Status** is updated by whoever changes it, in its own small docs commit: the
  implementer writes `done <hash>` after the implementation commit; `blocked` names the
  open question.
- **Depends on** must resolve: every T-id exists in this file or names a finished
  milestone (`S3-M0`), and the graph has no cycle. Tickets of earlier milestones are not
  cited; their artifacts are named in Consumes.
- **Commits** follow the Commit Practice in `CLAUDE.md`: each one is proposed to the author
  before it is made.

## Cutting tickets from the milestone's bullets

- One ticket does one thing. If a bullet does two things (build X and check Y), split it
  and say so in the Detail of both tickets.
- If two bullets cannot land as separate commits (one is useless without the other, or
  they touch the same function), merge them into one ticket and say so in Detail.
- Detail names the bullet a ticket comes from, by its first words, so coverage can be
  checked.
- A milestone with no bullets besides Why, Question and Done when is cut from its
  Question and its Done-when line.
- An Open Question that the spec sends to this milestone gets its own ticket, or is listed
  under Open questions for the author.
- Decisions the author must make (a pass condition, a stopping rule, a prompt list) are
  their own tickets with Produces = "the decision, written down in `<file>`". They are
  usually the first tickets in the file.
- A ticket that runs an experiment states its pass condition in Detail before the run, as
  the Process section of `S<x>-<name>.md` requires. If the author has not set it yet, a
  decision ticket comes first and the experiment ticket depends on it.
- A ticket that only runs something and reads the result (an evaluation, a batch) has
  Acceptance = the record it leaves behind, not the result's quality.

## Example

An illustrative ticket, not a ticket of any milestone:

```markdown
### T3 — Manifest schema and loader
- **Status:** todo
- **Produces:** `scripts/<module>/schema.py` (one entry: audio file, transcript, recording session, split) and `scripts/<module>/load.py` that reads the manifest CSV into typed entries.
- **Consumes:** the column list from T2.
- **Detail:**
  - From the bullet "Transcripts keep punctuation and capitalization": the loader keeps the text as written.
  - Unknown columns are an error, not a warning.
  - Check input: a hand-written three-row manifest under `scripts/<module>/fixtures/`.
  - Paths in this example are illustrative; the real layout is decided in T1.
- **Acceptance:** `python -m scripts.<module> --check <fixture>` exits 0 on the three-row manifest and 1 on a copy with a misspelled column.
- **Out of scope:** recording the audio (T4), the train/val/test split (T5), any evaluation.
- **Depends on:** T1, T2.
```

## Procedure for the agent that writes a ticket file

Read `CLAUDE.md`, then `S<x>-<name>.md` in full, then this file. Where `CLAUDE.md` and
`S<x>-<name>.md` differ, `S<x>-<name>.md` wins. Then:

- Goal & exit criterion points to the milestone in `S<x>-<name>.md` and copies only its
  Done-when line. Do not copy the milestone's bullets into the ticket file; they go stale.
- Cut the tickets from the milestone's bullets by the rules above. The dispatch prompt
  gives a target count; merge and split as the rules say, and name the bullet in Detail.
- Every ticket has every field; only Consumes may be left out. Out of scope is never
  empty; Depends on is "—" only when nothing comes before it.
- Acceptance is observable.
- Do not change `S<x>-<name>.md`. If it is ambiguous or wrong, list that under
  `## Open questions for the author` at the end of the ticket file instead of deciding it
  yourself.
- Report back: the ticket count, the dependency order in one line, and the open questions.

The dispatch prompt from the author is one line plus three variables: the milestone, the
target ticket count, and the files earlier milestones already produced. Example: "Write
the tickets for S3-M0 following docs/tasks/TEMPLATE.md. Aim for about 7 tickets. Files
from earlier milestones: none."

## Verification before the author reviews

A different session or subagent (Sonnet is enough) reads the ticket file, this file, and
the `S<x>-<name>.md` sections the tickets cite, then reports pass or fail per item:

- Every Depends on resolves to a ticket in the file or a finished milestone, and the graph
  has no cycle.
- Every Acceptance is observable: a command, a test, or a file property, not a judgement.
- Every bullet of the milestone in `S<x>-<name>.md`, other than Why, Question and Done
  when, is named in at least one ticket's Detail; a bullet in two tickets is a split, and
  both tickets say so.
- The milestone's exit criterion is covered by the union of the Acceptances.
- Every cited rule id and section name exists in `S<x>-<name>.md`.
- Every ticket that runs an experiment has its pass condition in Detail, or depends on the
  ticket that sets it.
- Every Open Question the spec sends to this milestone has a ticket, or is listed under
  Open questions for the author.
- No ticket does two things; every ticket has every field (only Consumes may be left
  out); Status is todo, or blocked with its open question named; no Out of scope is
  empty.
- Detail does not restate `S<x>-<name>.md`; rules appear as ids.
