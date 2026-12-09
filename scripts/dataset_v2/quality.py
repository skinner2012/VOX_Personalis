"""Quality scan of recorded takes for Dataset v2 (S3-M1 T13): ``scan-takes``.

Why: the author is Deaf, so nobody can check the takes by ear, as is usual for recorded speech.
T4 checks each take's signal while recording; nothing checks that a take says its prompt. This
scan measures every kept take before Dataset v2 is built and flags the ones worth a look. It
only flags: the author decides each flagged take in T15, and T14 leaves the excluded ones out.

How, per kept take of a session not scanned before:
- Signal measures on 20 ms RMS frames, after the first and last 150 ms are dropped (the Record
  and Stop presses are audible, T12): ``snr_db`` (90th minus 10th percentile) and how loud the
  first and last frames are against the speech (``start_rel_db``, ``end_rel_db``), which shows
  speech that began before Record or went on past Stop.
- Model measures with the S1-M7 adapter: ``own_loss``, the mean token cross-entropy of the
  take's prompt teacher-forced on its audio, and the same loss for every other prompt of the
  sheet in the same length layer. ``swap_rank`` > 1 means another prompt fits the audio better
  than the take's own, a strong sign of a misread or a mix-up (in the T12 pilot every take's own
  prompt ranked first, even where the greedy output had every word wrong). ``loss_z`` is a
  robust z-score of ``own_loss`` within its layer.

Sessions already in ``quality_scan.csv`` keep their rows and decisions, and sessions named in
``split_assignment.json`` are never scanned, so the frozen test session is never scored here
(the spec allows one run per model on a test split). Files in ``--results_dir`` hold no text;
the review file, which shows prompt text and the model's output, must be where git cannot track
it (T1's text location rule).
"""

import argparse
import csv
import json
import math
import sys
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Protocol

import numpy as np
import numpy.typing as npt
from scipy.signal import resample_poly

from .manifest import ASSIGNMENT_FILE, BuildError, load_sheets, read_assignment, read_sheet_rows
from .paths import check_text_output
from .take_checks import read_wav

SCAN_FILE = "quality_scan.csv"
SUMMARY_FILE = "quality_scan_summary.json"
# T14 imports these names: they are the valid ``reason`` values of excluded_takes.csv.
FLAGS = ["low_snr", "speech_at_start", "speech_at_end", "swap", "loss_outlier"]
COLUMNS = [
    "session_id",
    "prompt_id",
    "length_layer",
    "snr_db",
    "start_rel_db",
    "end_rel_db",
    "own_loss",
    "swap_rank",
    "best_other_prompt_id",
    "best_other_margin",
    "loss_z",
    "flags",
    "decision",
]
# Literal values as S3-M0 records them, so a reader can tell which model scored the takes.
BASE_MODEL = "openai/whisper-small.en"
TEXTNORM = "textnorm_v2"
MODEL_RATE = 16000
FRAME_S = 0.02
PRESS_S = 0.15  # the Record and Stop presses are audible for about this long (T12)
EDGE_FRAMES = 3
# Exclusion proposals in the review file (ticket writer's, T13): the author decides in T15.
PROPOSE_EXCLUDE = {"swap", "low_snr"}


@dataclass(frozen=True)
class Thresholds:
    """Flag thresholds; ticket writer's defaults from the T12 pilot (20 kept takes)."""

    # Pilot snr_db was 30.8-43.7; under 20 dB the room or another voice is loud next to speech.
    min_snr_db: float = 20.0
    # Pilot end_rel_db reached -10.2 once (last word still recognized), else at most -18.2;
    # -15 flags that kind of take for a look without flagging ordinary endings.
    max_start_rel_db: float = -15.0
    max_end_rel_db: float = -15.0
    # Robust z over a layer: 3 is the usual "clearly unusual" line for a MAD-based score.
    max_loss_z: float = 3.0


class Scorer(Protocol):
    """What the scan needs from a model; the tests pass a fake one and load no model."""

    def losses(self, audio: npt.NDArray[np.float32], texts: list[str]) -> list[float]:
        """Mean token cross-entropy of each text, teacher-forced on 16 kHz audio."""
        ...

    def transcribe(self, audio: npt.NDArray[np.float32]) -> str:
        """Greedy output (beam 1, temperature 0) on 16 kHz audio."""
        ...


class ScanError(Exception):
    """A reason the scan cannot run; printed, and the exit code is 1."""


# ---- Signal measures ------------------------------------------------------------------------


def frame_db(samples: npt.NDArray[np.float32], rate: int) -> npt.NDArray[np.float64]:
    """RMS in dBFS of 20 ms frames, with the first and last 150 ms dropped (button presses)."""
    cut = int(PRESS_S * rate)
    core = samples[cut : len(samples) - cut] if len(samples) > 2 * cut else samples
    size = max(1, int(FRAME_S * rate))
    n = len(core) // size
    if n < 2 * EDGE_FRAMES:
        raise ScanError("a take is too short to measure")  # T4 keeps no take under 1 s
    frames = core[: n * size].astype(np.float64).reshape(n, size)
    rms = np.sqrt((frames**2).mean(axis=1))
    return np.asarray(20 * np.log10(rms + 1e-12), dtype=np.float64)


def signal_measures(samples: npt.NDArray[np.float32], rate: int) -> dict[str, float]:
    """``snr_db``, ``start_rel_db`` and ``end_rel_db`` of one take."""
    db = frame_db(samples, rate)
    speech = float(np.percentile(db, 90))
    floor = float(np.percentile(db, 10))
    return {
        "snr_db": speech - floor,
        "start_rel_db": float(db[:EDGE_FRAMES].mean()) - speech,
        "end_rel_db": float(db[-EDGE_FRAMES:].mean()) - speech,
    }


def to_model_rate(samples: npt.NDArray[np.float32], rate: int) -> npt.NDArray[np.float32]:
    """Resample to the 16 kHz Whisper reads."""
    if rate == MODEL_RATE:
        return samples
    g = math.gcd(MODEL_RATE, rate)
    return np.asarray(resample_poly(samples, MODEL_RATE // g, rate // g), dtype=np.float32)


def robust_z(value: float, population: list[float]) -> float:
    """(value - median) / (1.4826 * MAD); 0 when the population has no spread to judge by."""
    arr = np.asarray(population, dtype=np.float64)
    med = float(np.median(arr))
    mad = float(np.median(np.abs(arr - med))) * 1.4826
    return 0.0 if mad == 0 else (value - med) / mad


# ---- Reading sessions -----------------------------------------------------------------------


@dataclass
class Take:
    """One kept take to scan, with the prompts it is compared against."""

    session_id: str
    prompt_id: str
    layer: str
    text: str
    wav: Path
    others: dict[str, str]  # prompt_id -> text, same sheet, same layer, not this prompt


def _read_rows(path: Path) -> list[dict[str, str]]:
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        raise ScanError(f"cannot read {path.name}: {exc}") from exc


def takes_to_scan(audio_root: Path, sheets_dir: Path, skip: set[str]) -> list[Take]:
    """Kept takes of every ended session under the root whose id is not in ``skip``.

    Open sessions are passed over (they can still change, T5); a session in ``skip`` was scanned
    before or is assigned to a split. The text comes from the sheet whose sha256 the session
    names, as in T6, so a later edit of the prompt list cannot change what a take is scored on.
    """
    if not audio_root.is_dir():
        raise ScanError("--audio_root is not a directory")
    sheets = load_sheets(sheets_dir)
    takes: list[Take] = []
    for directory in sorted(p for p in audio_root.iterdir() if p.is_dir()):
        meta_path = directory / "session.json"
        if not meta_path.is_file() or directory.name in skip:
            continue
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ScanError(f"cannot read {directory.name}/session.json: {exc}") from exc
        if meta.get("status") != "ended":
            continue
        sheet_path = sheets.get(str(meta.get("sheet_sha256")))
        if sheet_path is None:
            raise ScanError(f"no sheet under --sheets_dir matches session {directory.name}")
        sheet = read_sheet_rows(sheet_path)
        order = {pid: i for i, pid in enumerate(sheet)}
        kept = [r for r in _read_rows(directory / "takes.csv") if r.get("decision") == "keep"]
        for row in sorted(kept, key=lambda r: order.get(r["prompt_id"], len(order))):
            pid = row["prompt_id"]
            if pid not in sheet:
                raise ScanError(f"session {directory.name} kept a prompt not in its sheet")
            layer = sheet[pid]["length_layer"]
            others = {
                p: r["text"] for p, r in sheet.items() if p != pid and r["length_layer"] == layer
            }
            wav = directory / f"{directory.name}_{pid}.wav"
            takes.append(Take(directory.name, pid, layer, sheet[pid]["text"], wav, others))
    return takes


# ---- Scanning -------------------------------------------------------------------------------


def _fmt(value: float) -> str:
    return f"{value:.3f}"


def measure(take: Take, scorer: Scorer) -> tuple[dict[str, str], npt.NDArray[np.float32]]:
    """The measures of one take (without ``loss_z`` and flags), and its 16 kHz audio."""
    samples, rate = read_wav(take.wav)
    sig = signal_measures(samples, rate)
    audio = to_model_rate(samples, rate)
    ids = [take.prompt_id, *take.others]
    texts = [take.text, *take.others.values()]
    losses = scorer.losses(audio, texts)
    own = losses[0]
    # Rank 1 = lowest loss; ties count against the own prompt, so a tie is flagged, not hidden.
    rank = 1 + sum(1 for x in losses[1:] if x <= own)
    if len(ids) > 1:
        best = min(range(1, len(ids)), key=lambda i: losses[i])
        best_id, margin = ids[best], _fmt(losses[best] - own)
    else:
        best_id, margin = "", ""  # the only prompt of its layer in the sheet: nothing to swap
    row = {
        "session_id": take.session_id,
        "prompt_id": take.prompt_id,
        "length_layer": take.layer,
        "snr_db": _fmt(sig["snr_db"]),
        "start_rel_db": _fmt(sig["start_rel_db"]),
        "end_rel_db": _fmt(sig["end_rel_db"]),
        "own_loss": _fmt(own),
        "swap_rank": str(rank),
        "best_other_prompt_id": best_id,
        "best_other_margin": margin,
        "loss_z": "",
        "flags": "",
        "decision": "",
    }
    return row, audio


def flags_for(row: dict[str, str], th: Thresholds) -> list[str]:
    """Every flag a measured row raises, in ``FLAGS`` order."""
    raised = {
        "low_snr": float(row["snr_db"]) < th.min_snr_db,
        "speech_at_start": float(row["start_rel_db"]) > th.max_start_rel_db,
        "speech_at_end": float(row["end_rel_db"]) > th.max_end_rel_db,
        "swap": int(row["swap_rank"]) > 1,
        "loss_outlier": float(row["loss_z"]) > th.max_loss_z,
    }
    return [f for f in FLAGS if raised[f]]


def read_scan(path: Path) -> list[dict[str, str]]:
    """The existing ``quality_scan.csv``, or no rows; a file with other columns is refused."""
    if not path.exists():
        return []
    rows = _read_rows(path)
    with open(path, newline="", encoding="utf-8-sig") as f:
        header = next(csv.reader(f), [])
    if header != COLUMNS:
        raise ScanError(f"{path.name} has other columns than {SCAN_FILE} should")
    return rows


def scan(
    audio_root: Path,
    sheets_dir: Path,
    results_dir: Path,
    scorer: Scorer,
    th: Thresholds,
) -> tuple[list[dict[str, str]], list[dict[str, Any]]]:
    """Scan the new sessions; return all rows (old then new) and review entries for new flags."""
    scan_path = results_dir / SCAN_FILE
    existing = read_scan(scan_path)
    skip = {r["session_id"] for r in existing}
    assignment = results_dir / ASSIGNMENT_FILE
    if assignment.exists():
        skip |= set(read_assignment(assignment))
    takes = takes_to_scan(audio_root, sheets_dir, skip)

    measured = [(take, *measure(take, scorer)) for take in takes]
    new_rows: list[dict[str, str]] = []
    review: list[dict[str, Any]] = []
    for take, row, audio in measured:
        # loss_z over the whole layer as it stands: earlier rows keep their own values.
        population = [float(r["own_loss"]) for r in existing if r["length_layer"] == take.layer]
        population += [
            float(r["own_loss"]) for _, r, _ in measured if r["length_layer"] == take.layer
        ]
        row["loss_z"] = _fmt(robust_z(float(row["own_loss"]), population))
        raised = flags_for(row, th)
        row["flags"] = ";".join(raised)
        new_rows.append(row)
        if raised:
            review.append(
                {
                    "row": row,
                    "text": take.text,
                    "heard": scorer.transcribe(audio),
                    "best_text": take.others.get(row["best_other_prompt_id"], ""),
                    "proposed": "exclude" if PROPOSE_EXCLUDE & set(raised) else "keep",
                }
            )
    return existing + new_rows, review


# ---- Writing --------------------------------------------------------------------------------


def write_scan(path: Path, rows: list[dict[str, str]]) -> None:
    """Write ``quality_scan.csv`` through a temporary file, so a failure leaves the old one."""
    tmp = path.with_suffix(".csv.tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


def summary(rows: list[dict[str, str]], th: Thresholds, adapter: str) -> dict[str, Any]:
    """Counts over every row in the scan file, earlier runs included; no text.

    ``thresholds`` are this run's; rows of earlier runs keep the flags they got then.
    """
    per_flag = {f: sum(1 for r in rows if f in r["flags"].split(";")) for f in FLAGS}
    return {
        "takes_scanned": len(rows),
        "flagged": sum(1 for r in rows if r["flags"]),
        "per_flag": per_flag,
        "thresholds": asdict(th),
        "base_model": BASE_MODEL,
        "adapter_sha256": adapter,
        "textnorm": TEXTNORM,
    }


def review_markdown(entries: list[dict[str, Any]]) -> str:
    """The flagged takes for the author: prompt, what the model heard, the measures, a proposal."""
    lines = [
        "# Quality scan review (S3-M1 T15)",
        "",
        "For each take, write `keep` or `exclude` after Decision. The proposal is the scan's,",
        "not a decision; a bad score alone is not a reason to exclude.",
        "",
    ]
    for e in entries:
        r = e["row"]
        lines += [
            f"## {r['session_id']} {r['prompt_id']} ({r['length_layer']})",
            "",
            f"- Flags: {r['flags'].replace(';', ', ')}",
            f"- Prompt: {e['text']}",
            f"- Model heard: {e['heard']}",
        ]
        if r["best_other_prompt_id"]:
            lines.append(
                f"- Best other prompt: {r['best_other_prompt_id']}, {e['best_text']} "
                f"(margin {r['best_other_margin']})"
            )
        lines += [
            f"- Measures: snr {r['snr_db']} dB, start {r['start_rel_db']} dB, end "
            f"{r['end_rel_db']} dB, loss {r['own_loss']}, z {r['loss_z']}, rank {r['swap_rank']}",
            f"- Proposed: {e['proposed']}",
            "- Decision:",
            "",
        ]
    return "\n".join(lines)


# ---- The model ------------------------------------------------------------------------------


class WhisperScorer:
    """The S1-M7 adapter on ``small.en``, loaded as ``--eval_only`` loads it.

    Labels are built as ``scripts/fine_tuning/data.py`` builds training labels: ``textnorm_v2``,
    then the tokenizer's ids (start, no-timestamps, text, end). The loss is the cross-entropy of
    each token after the first given the ones before, so every prompt is scored the same way.
    The encoder runs once per take; only the decoder runs per prompt.
    """

    def __init__(self, checkpoint: str, device: str) -> None:
        # Imported here: torch, transformers and peft are slow to load and the tests do not
        # need them.
        import torch
        from baseline_eval.normalization import create_normalizer
        from fine_tuning.models import load_checkpoint

        self._torch = torch
        self.model, self.processor, self.device = load_checkpoint(checkpoint, "small.en", device)
        self.normalize = create_normalizer(version=2)

    def _features(self, audio: npt.NDArray[np.float32]) -> Any:
        feats = self.processor(audio, sampling_rate=MODEL_RATE, return_tensors="pt")
        return feats.input_features.to(self.device)

    def losses(self, audio: npt.NDArray[np.float32], texts: list[str]) -> list[float]:
        torch = self._torch
        with torch.no_grad():
            enc = self.model.get_encoder()(self._features(audio))
            out = []
            for text in texts:
                ids = self.processor.tokenizer(self.normalize(text)).input_ids  # type: ignore[attr-defined]
                lab = torch.tensor([ids], device=self.device)
                logits = self.model(encoder_outputs=enc, decoder_input_ids=lab[:, :-1]).logits
                loss = torch.nn.functional.cross_entropy(logits[0], lab[0, 1:])
                out.append(float(loss.item()))
        return out

    def transcribe(self, audio: npt.NDArray[np.float32]) -> str:
        with self._torch.no_grad():
            ids = self.model.generate(
                input_features=self._features(audio), num_beams=1, do_sample=False
            )
        return str(self.processor.batch_decode(ids, skip_special_tokens=True)[0]).strip()


# ---- CLI ------------------------------------------------------------------------------------


class LazyScorer:
    """Makes the real scorer on first use, so a run with no new session loads no model."""

    def __init__(self, make: Callable[[], Scorer]) -> None:
        self._make = make
        self._scorer: Scorer | None = None

    def _get(self) -> Scorer:
        if self._scorer is None:
            self._scorer = self._make()
        return self._scorer

    def losses(self, audio: npt.NDArray[np.float32], texts: list[str]) -> list[float]:
        return self._get().losses(audio, texts)

    def transcribe(self, audio: npt.NDArray[np.float32]) -> str:
        return self._get().transcribe(audio)


def run(
    args: argparse.Namespace,
    make_scorer: Callable[[], Scorer],
    adapter_hash: Callable[[str], str],
) -> int:
    """scan-takes with the given model factory and adapter hash (the tests pass fakes)."""
    review_out = Path(args.review_out)
    problem = check_text_output(review_out)
    if problem:
        print(f"scan-takes: {problem}", file=sys.stderr)
        return 1
    # The author writes decisions into the review file, so an old one is never overwritten.
    if review_out.exists():
        print(f"scan-takes: {review_out} exists; give a new review file", file=sys.stderr)
        return 1
    th = Thresholds(
        min_snr_db=args.min_snr_db,
        max_start_rel_db=args.max_start_rel_db,
        max_end_rel_db=args.max_end_rel_db,
        max_loss_z=args.max_loss_z,
    )
    results = Path(args.results_dir)
    try:
        scorer = LazyScorer(make_scorer)
        rows, review = scan(Path(args.audio_root), Path(args.sheets_dir), results, scorer, th)
        adapter = adapter_hash(args.checkpoint)
        # Order matters. The scan file is what marks a session as scanned, so it is written
        # last: if the review file or the summary cannot be written, the sessions stay unscanned
        # and a rerun produces their review again instead of skipping them for good.
        if review:
            review_out.parent.mkdir(parents=True, exist_ok=True)
            with open(review_out, "x", encoding="utf-8") as f:  # "x": never overwrite
                f.write(review_markdown(review))
        results.mkdir(parents=True, exist_ok=True)
        summary_tmp = results / (SUMMARY_FILE + ".tmp")
        summary_tmp.write_text(
            json.dumps(summary(rows, th, adapter), indent=2) + "\n", encoding="utf-8"
        )
        summary_tmp.replace(results / SUMMARY_FILE)
        write_scan(results / SCAN_FILE, rows)
    except (ScanError, BuildError, ValueError, OSError) as exc:
        print(f"scan-takes: {exc}", file=sys.stderr)
        return 1
    print(f"scan-takes: {len(rows)} rows in {SCAN_FILE}; {len(review)} new flagged take(s)")
    return 0


def _adapter_sha256(checkpoint: str) -> str:
    """The adapter hash as S3-M0 computes it (imported here: it pulls in the training stack)."""
    from fine_tuning.run_record import adapter_sha256

    return adapter_sha256(checkpoint)


def cmd_scan(args: argparse.Namespace) -> int:
    """The real command: the S1-M7 scorer."""
    return run(args, lambda: WhisperScorer(args.checkpoint, args.device), _adapter_sha256)


def register(subparsers: Any) -> None:
    """Add ``scan-takes`` to the dataset_v2 CLI."""
    d = Thresholds()
    p = subparsers.add_parser("scan-takes", help="Flag kept takes for review (S3-M1 T13)")
    p.add_argument("--audio_root", required=True, help="Directory holding the sessions")
    p.add_argument("--sheets_dir", required=True, help="Directory of the session sheets")
    p.add_argument("--checkpoint", required=True, help="S1-M7 batch 2 LoRA adapter directory")
    p.add_argument("--results_dir", required=True, help="Text-free scan files go here")
    p.add_argument("--review_out", required=True, help="New review file (holds text; untracked)")
    p.add_argument("--device", default="cpu", help="Torch device for the model")
    p.add_argument("--min_snr_db", type=float, default=d.min_snr_db)
    p.add_argument("--max_start_rel_db", type=float, default=d.max_start_rel_db)
    p.add_argument("--max_end_rel_db", type=float, default=d.max_end_rel_db)
    p.add_argument("--max_loss_z", type=float, default=d.max_loss_z)
    p.set_defaults(func=cmd_scan)
