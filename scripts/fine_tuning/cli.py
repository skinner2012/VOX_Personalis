"""CLI and pipeline orchestration for fine-tuning.

The ``--eval_only --eval_split test`` branch (S3-M0 T7) is the only way this CLI decodes the
frozen test split. It stops with ``FrozenTestError`` (exit code 3) before any model or audio is
loaded when the Stage 3 audit log already has the model, when the val record does not vouch
for the same adapter and decoding, or when the manifest was not verified against the frozen
test list. A run counts only once it has finished, so the log row is appended after decoding
and before anything is written or printed.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd  # type: ignore[import-untyped]

# Reuse S1-M2 normalization
from baseline_eval.normalization import create_normalizer

from fine_tuning import run_record
from fine_tuning.audit import (
    FrozenTestError,
    append_stage3_audit_row,
    assert_test_not_run,
    get_git_commit_sha,
    stage3_config_hash,
)
from fine_tuning.data import (
    create_hf_dataset,
    load_manifest,
    prepare_dataset,
)
from fine_tuning.evaluation import run_full_evaluation
from fine_tuning.experiment_log import (
    CAPACITY_EXPERIMENT_IDS,
    INFERENCE_EXPERIMENT_IDS,
    TRAINING_EXPERIMENT_IDS,
)
from fine_tuning.experiments import run_controlled_experiment_pipeline
from fine_tuning.models import (
    MODEL_MAPPING,
    load_checkpoint,
    setup_model_and_processor,
)
from fine_tuning.reporting import (
    generate_metrics_json,
    generate_predictions_csv,
    generate_report_md,
    update_experiment_log,
)
from fine_tuning.run_record import (
    RUNTIME,
    TEXTNORM,
    adapter_sha256,
    build_run_record,
    compare_predictions,
    installed_versions,
    read_check_file,
    refuse_existing_record,
    render_report,
    repo_relative_path,
    validate_predictions_table,
    write_run_record,
)
from fine_tuning.slices import (
    add_error_type_classification,
    compute_all_slice_metrics,
    load_baseline_predictions,
)
from fine_tuning.training import (
    TrainingConfig,
    save_checkpoint,
    train_model,
)
from fine_tuning.wordcount_report import render_markdown, wordcount_report

# The one test set this code path can run. A constant, not an argument: the Stage 3 log's key
# is (test_set, adapter_sha256), and Dataset v2's test split needs its own rules (Open Question 8).
TEST_SET = "dataset_v1_test"
DEFAULT_AUDIT_LOG = run_record.REPO_ROOT / "results" / "S3_test_audit_log.csv"


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="VOX Personalis S1-M3: Fine-Tuning with LoRA",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Training mode (train + eval on val)
  python -m scripts.fine_tuning \\
    --manifest_path "./out/dataset_v1/YYYYMMDD/dataset_v1_manifest.csv" \\
    --baseline_metrics "./out/baseline_eval/YYYYMMDD/baseline_metrics.json"

  # Eval-only mode (test evaluation)
  python -m scripts.fine_tuning \\
    --manifest_path "./out/dataset_v1/YYYYMMDD/dataset_v1_manifest.csv" \\
    --baseline_metrics "./out/baseline_eval/YYYYMMDD/baseline_metrics.json" \\
    --checkpoint_path "./out/fine_tuning/YYYYMMDD/checkpoint" \\
    --eval_split test \\
    --eval_only \\
    --results_dir "./results/<milestone>/test_greedy" \\
    --val_record "./results/<milestone>/val_greedy/metrics.json" \\
    --milestone "<milestone>" \\
    --justification "Reason for the one run on the frozen test"
        """,
    )

    # Required arguments
    parser.add_argument(
        "--manifest_path",
        required=True,
        help="Path to Dataset v1 manifest CSV",
    )
    parser.add_argument(
        "--baseline_metrics",
        required=True,
        help="Path to S1-M2 baseline_metrics.json",
    )

    # Optional arguments
    parser.add_argument(
        "--out_dir",
        default="./out/fine_tuning",
        help="Output directory (default: ./out/fine_tuning)",
    )
    parser.add_argument(
        "--model",
        default="whisper-base.en",
        choices=["whisper-base.en", "whisper-small.en", "base.en", "small.en"],
        help="Model to fine-tune (default: whisper-base.en)",
    )
    parser.add_argument(
        "--lora_rank",
        type=int,
        default=8,
        choices=[8, 16],
        help="LoRA rank (default: 8)",
    )
    parser.add_argument(
        "--epochs",
        type=int,
        default=3,
        help="Training epochs (default: 3)",
    )
    parser.add_argument(
        "--batch_size",
        type=int,
        default=4,
        help="Training batch size (default: 4)",
    )
    parser.add_argument(
        "--lr",
        type=float,
        default=1e-4,
        help="Learning rate (default: 1e-4)",
    )
    parser.add_argument(
        "--device",
        default="cpu",
        choices=["cpu", "mps", "cuda"],
        help="Device (default: cpu)",
    )
    parser.add_argument(
        "--eval_split",
        default="val",
        choices=["val", "test"],
        help="Evaluation split (default: val)",
    )

    # Eval-only mode
    parser.add_argument(
        "--eval_only",
        action="store_true",
        help="Evaluation only mode (skip training)",
    )
    parser.add_argument(
        "--checkpoint_path",
        help="Path to checkpoint for eval-only mode",
    )
    parser.add_argument(
        "--justification",
        help="Justification for test evaluation (required for --eval_split test)",
    )

    parser.add_argument(
        "--results_dir",
        help=(
            "Eval-only: write predictions.csv, metrics.json and report.md here (S3-M0 T6). "
            "Needs the check file that scripts.dataset_versioning.localize writes beside the "
            "manifest. Required for --eval_split test, where it must be inside the repository"
        ),
    )
    parser.add_argument(
        "--val_record",
        help=(
            "Eval-only, test split: metrics.json of the val run of the same adapter and "
            "decoding, with reproduction.identical true (the val lock, S3-M0 T7)"
        ),
    )
    parser.add_argument(
        "--milestone",
        help="Eval-only, test split: milestone named in the Stage 3 log row, e.g. S3-M0",
    )
    parser.add_argument(
        "--expect_predictions",
        help=(
            "Eval-only with --results_dir: earlier predictions CSV inside the repository; "
            "the record gets a reproduction block comparing hypotheses clip by clip"
        ),
    )

    # Baseline predictions for error-type slicing
    parser.add_argument(
        "--baseline_predictions",
        help="Path to baseline_predictions.csv for error-type slicing",
    )

    # Decoding parameters
    parser.add_argument(
        "--beam_size",
        type=int,
        default=1,
        help="Beam size for decoding (1=greedy, default: 1)",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.0,
        help="Sampling temperature (0.0=deterministic, default: 0.0)",
    )

    # Controlled experiment flags
    parser.add_argument(
        "--experiment_id",
        choices=[
            *INFERENCE_EXPERIMENT_IDS,
            *TRAINING_EXPERIMENT_IDS,
            "assemble",
            *CAPACITY_EXPERIMENT_IDS,
        ],
        help=(
            "Experiment to run (inference_1/inference_2=hygiene, "
            "training_1-3=regularization, assemble=build v1.1, "
            "small_en/small_en_oom_fallback=capacity scaling)"
        ),
    )
    parser.add_argument(
        "--model_v1_checkpoint",
        help="Path to Model v1 checkpoint directory (required for controlled experiments)",
    )
    parser.add_argument(
        "--decode_config",
        help="Path to DECODE_V1.json (required for controlled experiments)",
    )
    parser.add_argument(
        "--error_analysis_csv",
        help="Path to M4a comparative_analysis.csv"
        "for diagnostic slices in capacity scaling report)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Reproducibility seed for training experiments (default: 42)",
    )
    parser.add_argument(
        "--dropout",
        type=float,
        default=0.1,
        help="LoRA dropout override for experiments (default: 0.1)",
    )
    parser.add_argument(
        "--weight_decay",
        type=float,
        default=0.0,
        help="Weight decay for training experiments (default: 0.0)",
    )
    parser.add_argument(
        "--explicit_attn_mask",
        action="store_true",
        help="Pass explicit attention mask in inference (C1 hygiene experiment)",
    )
    parser.add_argument(
        "--n_reproducibility_runs",
        type=int,
        default=3,
        help="Number of inference runs for inference experiment variance check (default: 3)",
    )

    # Logging
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Verbose output",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="Suppress non-error output",
    )

    return parser.parse_args()


def validate_args(args: argparse.Namespace) -> None:
    """Validate command line arguments."""
    # Check required files exist
    if not Path(args.manifest_path).exists():
        raise FileNotFoundError(f"Manifest not found: {args.manifest_path}")

    if not Path(args.baseline_metrics).exists():
        raise FileNotFoundError(f"Baseline metrics not found: {args.baseline_metrics}")

    # --eval_only and --experiment_id are different pipelines; main() would silently take the
    # experiment one and ignore --eval_only. And the test split is only reachable through the
    # eval-only branch, which is the one with the Stage 3 log (S3-M0 T7).
    if args.eval_only and args.experiment_id:
        raise ValueError("--eval_only and --experiment_id cannot be combined")
    if args.eval_split == "test" and not args.eval_only:
        raise ValueError("--eval_split test needs --eval_only (the only path with the test log)")

    # Eval-only mode requires checkpoint
    if args.eval_only and not args.checkpoint_path:
        raise ValueError("--checkpoint_path required for --eval_only mode")

    # Test evaluation requires justification
    if args.eval_split == "test" and not args.justification:
        raise ValueError("--justification required for test evaluation")

    # Check checkpoint exists in eval-only mode
    if args.eval_only and not Path(args.checkpoint_path).exists():
        raise FileNotFoundError(f"Checkpoint not found: {args.checkpoint_path}")

    # The run record (S3-M0 T6) and the test branch (T7) belong to --eval_only. A flag that
    # the chosen mode does not read is refused instead of being silently ignored.
    if args.results_dir or args.expect_predictions:
        if not args.eval_only:
            raise ValueError("--results_dir and --expect_predictions need --eval_only")
    if args.eval_only and args.eval_split == "test":
        # The test branch has no way around the Stage 3 log, so everything it logs is required.
        for flag in ("results_dir", "val_record", "milestone"):
            if not getattr(args, flag):
                raise ValueError(f"--{flag} required for --eval_only --eval_split test")
        if args.expect_predictions:
            raise ValueError("--expect_predictions is not available for --eval_split test")
    else:
        for flag in ("val_record", "milestone"):
            if getattr(args, flag):
                raise ValueError(f"--{flag} is for --eval_only --eval_split test only")
    if args.expect_predictions:
        if not args.results_dir:
            raise ValueError("--expect_predictions needs --results_dir")
        if not Path(args.expect_predictions).is_file():
            raise FileNotFoundError(f"Expected predictions not found: {args.expect_predictions}")


def load_baseline_metrics_json(path: str | Path) -> dict:
    """Load baseline metrics JSON."""
    with open(path) as f:
        result: dict = json.load(f)
        return result


def run_training_pipeline(args: argparse.Namespace) -> int:
    """
    Run training + evaluation pipeline.

    Returns exit code.
    """
    verbose = args.verbose and not args.quiet

    # Create output directory with timestamp
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = Path(args.out_dir) / timestamp
    out_dir.mkdir(parents=True, exist_ok=True)

    if verbose:
        print(f"Output directory: {out_dir}")

    # Create approach label
    model_short = args.model.replace("whisper-", "").replace(".en", "")
    approach = f"{model_short}_r{args.lora_rank}"

    # Load baseline metrics
    try:
        baseline_metrics = load_baseline_metrics_json(args.baseline_metrics)
    except FileNotFoundError as e:
        raise FileNotFoundError(f"Loading baseline metrics: {e}") from e
    except json.JSONDecodeError as e:
        raise ValueError(f"Loading baseline metrics: invalid JSON - {e}") from e

    # Create normalizer (textnorm_v2)
    normalizer = create_normalizer(version=2)

    if verbose:
        print("\n=== Phase 1: Loading Data ===")

    # Load manifest for train and val
    try:
        train_df = load_manifest(args.manifest_path, "train")
    except (FileNotFoundError, ValueError) as e:
        raise type(e)(f"Loading train split: {e}") from e

    try:
        val_df = load_manifest(args.manifest_path, "val")
    except (FileNotFoundError, ValueError) as e:
        raise type(e)(f"Loading val split: {e}") from e

    if verbose:
        print(f"Train samples: {len(train_df)}")
        print(f"Val samples: {len(val_df)}")

    # Setup model
    if verbose:
        print("\n=== Phase 2: Loading Model ===")

    model, processor, actual_device = setup_model_and_processor(
        model_name=args.model,
        lora_rank=args.lora_rank,
        device=args.device,
    )

    # Prepare datasets
    if verbose:
        print("\n=== Phase 3: Preparing Datasets ===")

    train_hf = create_hf_dataset(train_df)
    val_hf = create_hf_dataset(val_df)

    train_prepared = prepare_dataset(train_hf, processor, normalizer, verbose=verbose)
    val_prepared = prepare_dataset(val_hf, processor, normalizer, verbose=verbose)

    # Training config
    training_config = TrainingConfig(
        output_dir=str(out_dir),
        epochs=args.epochs,
        batch_size=args.batch_size,
        learning_rate=args.lr,
        device=actual_device,
        disable_tqdm=not verbose,  # Show progress bars when verbose
    )

    # Train
    if verbose:
        print("\n=== Phase 4: Training ===")

    model, training_metrics = train_model(
        model=model,
        processor=processor,
        train_dataset=train_prepared,
        eval_dataset=val_prepared,
        normalizer=normalizer,
        config=training_config,
        verbose=verbose,
    )

    # Save checkpoint
    checkpoint_dir = save_checkpoint(
        model=model,
        processor=processor,
        output_dir=out_dir,
        training_config={
            "model": args.model,
            "lora_rank": args.lora_rank,
            "epochs": args.epochs,
            "batch_size": args.batch_size,
            "learning_rate": args.lr,
        },
    )

    # Evaluate on val
    if verbose:
        print("\n=== Phase 5: Evaluation ===")

    # Ensure model is on correct device (Trainer may have moved it)
    model = model.to(actual_device)

    predictions_df, eval_results = run_full_evaluation(
        model=model,
        processor=processor,
        manifest_df=val_df,
        prepared_dataset=val_prepared,
        normalizer=normalizer,
        baseline_metrics=baseline_metrics,
        split="val",
        device=actual_device,
        verbose=verbose,
        beam_size=args.beam_size,
        temperature=args.temperature,
    )

    # Determine baseline predictions path for error-type slicing
    baseline_pred_path = args.baseline_predictions
    if not baseline_pred_path:
        # Try to find it automatically
        baseline_dir = Path(args.baseline_metrics).parent
        auto_path = baseline_dir / "baseline_predictions.csv"
        if auto_path.exists():
            baseline_pred_path = str(auto_path)

    # Compute slice metrics (this handles error-type classification internally)
    slice_metrics = compute_all_slice_metrics(
        predictions_df,
        baseline_pred_path,
    )

    # If error-type slices were computed, add the classification to predictions_df for CSV output
    if baseline_pred_path and slice_metrics.get("by_error_type"):
        try:
            baseline_pred_df = load_baseline_predictions(baseline_pred_path)
            predictions_df = add_error_type_classification(predictions_df, baseline_pred_df)
        except Exception as e:
            if verbose:
                print(f"WARNING: Could not add error types to predictions: {e}")

    # Generate outputs
    if verbose:
        print("\n=== Phase 6: Generating Outputs ===")

    # Predictions CSV
    pred_path = out_dir / f"{approach}_predictions.csv"
    generate_predictions_csv(predictions_df, pred_path)
    if verbose:
        print(f"Generated: {pred_path}")

    # Metrics JSON
    baseline_ref = {
        "metrics_file": str(args.baseline_metrics),
        "baseline_wer": baseline_metrics.get("aggregate", {}).get("val", {}).get("wer", 0),
        "normalization_version": "textnorm_v1",
        "jiwer_version": baseline_metrics.get("tool_versions", {}).get("jiwer", "unknown"),
    }

    eval_results["epochs_trained"] = training_metrics.get("epochs_trained", args.epochs)

    metrics_path = out_dir / f"{approach}_metrics.json"
    generate_metrics_json(
        model=args.model,
        approach=approach,
        lora_rank=args.lora_rank,
        training_time_sec=training_metrics["training_time_sec"],
        device=actual_device,
        baseline_reference=baseline_ref,
        eval_results=eval_results,
        slice_metrics=slice_metrics,
        wer_history=training_metrics.get("wer_history"),
        output_path=metrics_path,
    )
    if verbose:
        print(f"Generated: {metrics_path}")

    # Report
    report_path = out_dir / "fine_tuning_report.md"
    generate_report_md(
        model=args.model,
        approach=approach,
        lora_rank=args.lora_rank,
        training_time_sec=training_metrics["training_time_sec"],
        device=actual_device,
        baseline_reference=baseline_ref,
        eval_results=eval_results,
        slice_metrics=slice_metrics,
        wer_history=training_metrics.get("wer_history"),
        output_path=report_path,
    )
    if verbose:
        print(f"Generated: {report_path}")

    # Update experiment log
    exp_log_path = Path(args.out_dir) / "experiment_log.csv"
    comparison = eval_results.get("comparison", {})
    update_experiment_log(
        log_path=exp_log_path,
        experiment_id=timestamp,
        model=args.model,
        approach=approach,
        lora_rank=args.lora_rank,
        epochs=training_metrics.get("epochs_trained", args.epochs),
        device=actual_device,
        training_time_sec=training_metrics["training_time_sec"],
        baseline_wer=comparison.get("baseline_wer", 0),
        val_wer=comparison.get("finetuned_wer", 0),
        relative_improvement_pct=comparison.get("relative_improvement_pct", 0),
        checkpoint_path=str(checkpoint_dir),
    )
    if verbose:
        print(f"Updated: {exp_log_path}")

    # Summary
    print("\n" + "=" * 60)
    print("TRAINING COMPLETE")
    print("=" * 60)
    print(f"Model: {args.model}")
    print(f"LoRA rank: {args.lora_rank}")
    print(f"Training time: {training_metrics['training_time_sec'] / 60:.1f} minutes")
    print(f"Val WER: {comparison.get('finetuned_wer', 0):.2%}")
    print(f"Baseline WER: {comparison.get('baseline_wer', 0):.2%}")
    print(f"Improvement: {comparison.get('relative_improvement_pct', 0):.1f}%")
    print(f"Checkpoint: {checkpoint_dir}")
    print("=" * 60)

    return 0


def _read_json_for_lock(path: Path, what: str) -> dict:
    """Read a JSON object the test lock depends on; any defect is a refusal, not an error.

    The test run cannot be repeated, so a record that is missing or unreadable must stop it
    (exit 3) rather than be treated as a usage mistake (exit 2).
    """
    if not path.is_file():
        raise FrozenTestError(f"{what} not found: {path.name}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise FrozenTestError(f"{what} is not readable JSON: {path.name}") from exc
    if not isinstance(data, dict):
        raise FrozenTestError(f"{what} is not a JSON object: {path.name}")
    return data


def _is_int(value: object) -> bool:
    """True for a real int; bool is an int subclass in Python and must not pass as a count."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_val_lock(
    args: argparse.Namespace, adapter: str, manifest_sha: str, base_model: str
) -> float:
    """Refuse unless the val record vouches for this exact run; return its WER.

    The order val, then test holds only if the val run reproduced the earlier numbers on the
    same adapter bytes, the same manifest, the same base model and device, the same decoding
    and the same package versions. Anything else and the test would measure something that
    val never showed to be right. Each comparison is strict (``is True``, no bool as a count)
    so that a truthy stand-in cannot pass.
    """
    val = _read_json_for_lock(Path(args.val_record), "Val record")
    if val.get("split") != "val":
        raise FrozenTestError("--val_record is not the record of a val run")
    reproduction = val.get("reproduction")
    if not isinstance(reproduction, dict) or reproduction.get("identical") is not True:
        raise FrozenTestError("The val record does not say reproduction.identical is true")
    # identical alone is not enough: a hand-edited block could say true over differing clips,
    # or compare fewer clips than the val split has.
    if not _is_int(reproduction.get("n_different")) or reproduction["n_different"] != 0:
        raise FrozenTestError("The val record's reproduction.n_different is not 0")
    n_clips = val.get("n_clips")
    n_compared = reproduction.get("n_compared")
    if not _is_int(n_clips) or not _is_int(n_compared) or n_compared != n_clips:
        raise FrozenTestError("The val record's reproduction.n_compared is not its n_clips")
    if val.get("adapter_sha256") != adapter:
        raise FrozenTestError("The val record is for another adapter")
    if val.get("manifest_sha256") != manifest_sha:
        raise FrozenTestError("The val record is for another manifest")
    if val.get("base_model") != base_model:
        raise FrozenTestError("The val record is for another base model")
    if val.get("device") != args.device:
        raise FrozenTestError("The val record was run on another device")
    # bool is an int in Python: reject it so that "true" cannot pass for beam size 1.
    val_beam = val.get("beam_size")
    if isinstance(val_beam, bool) or val_beam != args.beam_size:
        raise FrozenTestError("The val record was decoded with another beam_size")
    val_temperature = val.get("temperature")
    if isinstance(val_temperature, bool) or val_temperature != args.temperature:
        raise FrozenTestError("The val record was decoded with another temperature")
    if val.get("versions") != installed_versions():
        raise FrozenTestError("The val record was made with other package versions")
    val_wer = val.get("wer")
    if isinstance(val_wer, bool) or not isinstance(val_wer, int | float):
        raise FrozenTestError("The val record has no numeric wer")
    return float(val_wer)


def _check_frozen_manifest(manifest_path: str | Path) -> tuple[str, int]:
    """Refuse unless T3's check file shows the manifest matches the audio and the frozen list.

    Returns the manifest's sha256 and its number of test clips. A null ``frozen_test_matches``
    means the local manifest was made without ``--frozen_test``, so nothing shows these are
    the frozen 365 clips: refused. This runs on the test branch instead of ``read_check_file``
    (which raises ValueError, exit 2) because on a test run a missing or doubtful check file
    is a refusal.
    """
    manifest_path = Path(manifest_path)
    check = _read_json_for_lock(
        manifest_path.with_name(manifest_path.name + ".check.json"), "Manifest check file"
    )
    if not _is_int(check.get("n_mismatches")) or check["n_mismatches"] != 0:
        raise FrozenTestError("The manifest check file does not show n_mismatches 0")
    if check.get("frozen_test_matches") is not True:
        raise FrozenTestError("The manifest check file does not show frozen_test_matches true")
    manifest_sha = check.get("source_manifest_sha256")
    if not isinstance(manifest_sha, str) or not re.fullmatch(r"[0-9a-f]{64}", manifest_sha):
        raise FrozenTestError("The manifest check file has no valid source_manifest_sha256")
    per_split = check.get("clips_per_split")
    n_test = per_split.get("test") if isinstance(per_split, dict) else None
    if not _is_int(n_test):
        raise FrozenTestError("The manifest check file has no clips_per_split.test")
    return manifest_sha, n_test


def _git_output(*git_args: str, cwd: str | Path | None = None) -> str:
    """Run git and return stdout; any failure is a refusal, since the checkout is unproven."""
    try:
        result = subprocess.run(["git", *git_args], capture_output=True, text=True, cwd=cwd)
    except OSError as exc:
        raise FrozenTestError("git is not available; the checkout cannot be verified") from exc
    if result.returncode != 0:
        raise FrozenTestError(f"git {' '.join(git_args)} failed; the checkout cannot be verified")
    return result.stdout.strip()


def _check_git_state() -> None:
    """Refuse unless the code that runs is the committed code of this repository.

    ``git_commit_sha`` in the log row is only evidence of what ran if the tracked files match
    that commit, so tracked changes refuse the run. Untracked files are allowed: a training
    run writes untracked results into the tree. The working directory must belong to this
    repository too, or a relative path could point into another checkout.
    """
    root = run_record.REPO_ROOT
    if get_git_commit_sha() == "unknown":
        raise FrozenTestError("git_commit_sha is unknown; the run would not name its code")
    if Path(_git_output("rev-parse", "--show-toplevel")).resolve() != root.resolve():
        raise FrozenTestError("The working directory is not inside this repository")
    if _git_output("status", "--porcelain", "--untracked-files=no", cwd=root):
        raise FrozenTestError("The working tree has uncommitted changes to tracked files")


def _repo_relative_results_dir(results_dir: str | Path) -> str:
    """``results_dir`` as a repository-relative path for the log row; refuse any other path.

    The log is committed, so a machine path must never reach it. ``REPO_ROOT`` is read from
    the module at call time so that tests can point it at a temporary directory.
    """
    try:
        return Path(results_dir).resolve().relative_to(run_record.REPO_ROOT).as_posix()
    except ValueError as exc:
        raise ValueError("--results_dir must be inside the repository for a test run") from exc


def _check_results_dir_writable(results_dir: str | Path) -> None:
    """Refuse unless the record can be written, found by the nearest ancestor that exists.

    Finding out after a CPU decoding of the test split that the record cannot be written
    would leave a log row and no files; it is cheaper to ask before the model loads.
    """
    ancestor = Path(results_dir).resolve()
    while not ancestor.exists():
        ancestor = ancestor.parent
    if not ancestor.is_dir() or not os.access(ancestor, os.W_OK | os.X_OK):
        raise FrozenTestError("--results_dir cannot be created or written")


def prepare_test_run(args: argparse.Namespace) -> dict:
    """All checks of a test run, in this order, before the model or any audio is touched.

    1. the Stage 3 log already has this adapter on this test set (T5's guard),
    2. the checkout is clean and is this repository,
    3. the manifest check file, 4. the val lock (which compares with the check file, so the
    check file is read first),
    5. the results directory is writable.
    All of these raise ``FrozenTestError`` (exit 3) and come before T6's own check of the
    check file, which would exit 2. Only then do the usage-level checks (the results
    directory is inside the repository and holds no record yet) run, exit 2.
    """
    adapter = adapter_sha256(args.checkpoint_path)
    assert_test_not_run(DEFAULT_AUDIT_LOG, TEST_SET, adapter)
    _check_git_state()
    manifest_sha, n_test = _check_frozen_manifest(args.manifest_path)
    base_model = MODEL_MAPPING.get(args.model, args.model)
    val_wer = _check_val_lock(args, adapter, manifest_sha, base_model)
    _check_results_dir_writable(args.results_dir)
    results_rel = _repo_relative_results_dir(args.results_dir)
    refuse_existing_record(args.results_dir)
    return {
        "val_wer": val_wer,
        "results_rel": results_rel,
        "manifest_sha256": manifest_sha,
        "n_test": n_test,
        "adapter_sha256": adapter,
    }


def _render_record_files(predictions: pd.DataFrame, record: dict) -> dict[str, bytes]:
    """The three record files as bytes, built in memory, with nothing written to results_dir.

    Everything that can fail on content is done here, before the log row is appended; what
    follows the append is only raw writes. The content is the same as ``write_run_record``
    writes (a test compares them), which cannot render without writing. The predictions
    go through the Stage 1 writer into a scratch directory so the columns stay its own.
    """
    df = predictions[predictions["split"] == record["split"]]
    with tempfile.TemporaryDirectory() as scratch:
        scratch_csv = Path(scratch) / "predictions.csv"
        generate_predictions_csv(df, scratch_csv)
        predictions_csv = scratch_csv.read_bytes()
    table = render_markdown(wordcount_report(df))
    return {
        "predictions.csv": predictions_csv,
        "metrics.json": (json.dumps(record, indent=2) + "\n").encode("utf-8"),
        "report.md": render_report(record, table).encode("utf-8"),
    }


def _write_record_files(results_dir: str | Path, files: dict[str, bytes]) -> None:
    """Raw writes of the rendered record; kept apart so a test can make them fail."""
    results_dir = Path(results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (results_dir / name).write_bytes(content)


def run_eval_only_pipeline(args: argparse.Namespace) -> int:
    """
    Run evaluation-only pipeline.

    Returns exit code.
    """
    verbose = args.verbose and not args.quiet

    # Run-record inputs (T6) are all checked before anything is created or loaded: a manifest
    # without a check file, an unreadable adapter or an expectation outside the repository
    # must stop the run before the model loads, not after an hour of decoding.
    record_inputs: dict | None = None
    is_test = args.eval_split == "test"
    test_run: dict | None = None
    if is_test:
        # The test path never takes the T6 branch below: its checks are stricter and exit 3.
        test_run = prepare_test_run(args)
        record_inputs = {
            "manifest_sha256": test_run["manifest_sha256"],
            "adapter_sha256": test_run["adapter_sha256"],
        }
    elif args.results_dir:
        refuse_existing_record(args.results_dir)
        check = read_check_file(args.manifest_path)
        record_inputs = {
            "manifest_sha256": check["source_manifest_sha256"],
            "adapter_sha256": adapter_sha256(args.checkpoint_path),
        }
        if args.expect_predictions:
            record_inputs["compared_with"] = repo_relative_path(args.expect_predictions)
            earlier = pd.read_csv(args.expect_predictions, keep_default_na=False)
            validate_predictions_table(earlier, "Earlier")
            record_inputs["earlier"] = earlier

    # Create output directory
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = Path(args.out_dir) / f"eval_{timestamp}"
    if not args.results_dir:
        out_dir.mkdir(parents=True, exist_ok=True)

    # Create approach label
    model_short = args.model.replace("whisper-", "").replace(".en", "")
    approach = f"{model_short}_eval"

    # Load baseline metrics
    try:
        baseline_metrics = load_baseline_metrics_json(args.baseline_metrics)
    except FileNotFoundError as e:
        raise FileNotFoundError(f"Loading baseline metrics: {e}") from e
    except json.JSONDecodeError as e:
        raise ValueError(f"Loading baseline metrics: invalid JSON - {e}") from e

    # Create normalizer (textnorm_v2)
    normalizer = create_normalizer(version=2)

    # Load manifest
    try:
        eval_df = load_manifest(args.manifest_path, args.eval_split)
    except (FileNotFoundError, ValueError) as e:
        raise type(e)(f"Loading {args.eval_split} split: {e}") from e

    # The check file counted the test clips when it verified the audio; a manifest that now
    # has another number is not the one that was verified. Still before any model or audio.
    if test_run is not None and len(eval_df) != test_run["n_test"]:
        raise FrozenTestError(
            f"The manifest has {len(eval_df)} test clips, the check file says {test_run['n_test']}"
        )

    if verbose:
        print(f"Eval samples ({args.eval_split}): {len(eval_df)}")

    # Load checkpoint
    if verbose:
        print("\nLoading checkpoint...")

    try:
        model, processor, actual_device = load_checkpoint(
            checkpoint_path=str(args.checkpoint_path),
            base_model_name=args.model,
            device=args.device,
        )
    except (FileNotFoundError, RuntimeError) as e:
        raise type(e)(f"Loading checkpoint: {e}") from e

    # Prepare dataset
    eval_hf = create_hf_dataset(eval_df)
    eval_prepared = prepare_dataset(eval_hf, processor, normalizer, verbose=verbose)

    # Evaluate
    predictions_df, eval_results = run_full_evaluation(
        model=model,
        processor=processor,
        manifest_df=eval_df,
        prepared_dataset=eval_prepared,
        normalizer=normalizer,
        baseline_metrics=baseline_metrics,
        split=args.eval_split,
        device=actual_device,
        # Silent on the test split: with -v it would print the WER before the log row exists,
        # and a run that cannot be logged must print nothing.
        verbose=verbose and not is_test,
        beam_size=args.beam_size,
        temperature=args.temperature,
    )

    if record_inputs is not None:
        # With --results_dir the record directory replaces the eval_<timestamp> output.
        reproduction = None
        if "earlier" in record_inputs:
            reproduction = compare_predictions(
                predictions_df, record_inputs["earlier"], record_inputs["compared_with"]
            )
        record = build_run_record(
            predictions_df,
            split=args.eval_split,
            beam_size=args.beam_size,
            temperature=args.temperature,
            base_model=MODEL_MAPPING.get(args.model, args.model),
            adapter_sha256=record_inputs["adapter_sha256"],
            manifest_sha256=record_inputs["manifest_sha256"],
            device=actual_device,
            reproduction=reproduction,
        )
        if test_run is not None:
            # Render first: after the append only raw writes may remain, so that a content
            # error cannot leave a log row without files.
            record_files = _render_record_files(predictions_df, record)
            # After decoding and before anything is written: a run counts once it has
            # finished, and if the append fails nothing else may be left behind.
            base_model = record["base_model"]
            append_stage3_audit_row(
                DEFAULT_AUDIT_LOG,
                {
                    "run_id": timestamp,
                    "model": args.model,
                    "test_run_timestamp": datetime.now(UTC).isoformat(),
                    "git_commit_sha": record["git_commit_sha"],
                    "config_hash": stage3_config_hash(
                        base_model,
                        record["adapter_sha256"],
                        RUNTIME,
                        record["beam_size"],
                        record["temperature"],
                        TEXTNORM,
                        TEST_SET,
                        record["manifest_sha256"],
                    ),
                    "val_wer": test_run["val_wer"],
                    "test_wer": record["wer"],
                    "justification": args.justification,
                    "base_model": base_model,
                    "adapter_sha256": record["adapter_sha256"],
                    "runtime": record["runtime"],
                    "beam_size": record["beam_size"],
                    "temperature": record["temperature"],
                    "textnorm": record["textnorm"],
                    "test_set": TEST_SET,
                    "manifest_sha256": record["manifest_sha256"],
                    "n_clips": record["n_clips"],
                    "milestone": args.milestone,
                    "results_dir": test_run["results_rel"],
                },
            )
            try:
                _write_record_files(args.results_dir, record_files)
            except OSError as exc:
                # The row exists and the run cannot be repeated, so the predictions must not
                # be lost: keep them under out/ and say where.
                fallback = Path(args.out_dir) / f"eval_{timestamp}_test_predictions.csv"
                fallback.parent.mkdir(parents=True, exist_ok=True)
                fallback.write_bytes(record_files["predictions.csv"])
                print(
                    f"ERROR: the log row was written but the record could not be: {exc}. "
                    f"Predictions saved to {fallback}",
                    file=sys.stderr,
                )
                return 1
        else:
            write_run_record(args.results_dir, predictions_df, record)
        if verbose:
            print("Wrote run record to the results directory")
    else:
        # Generate predictions CSV
        pred_path = out_dir / f"{approach}_{args.eval_split}_predictions.csv"
        generate_predictions_csv(predictions_df, pred_path)
        if verbose:
            print(f"Generated: {pred_path}")

    # Summary
    comparison = eval_results.get("comparison", {})
    print("\n" + "=" * 60)
    print(f"{args.eval_split.upper()} EVALUATION COMPLETE")
    print("=" * 60)
    print(f"WER: {comparison.get('finetuned_wer', 0):.2%}")
    print(f"Baseline WER: {comparison.get('baseline_wer', 0):.2%}")
    print(f"Improvement: {comparison.get('relative_improvement_pct', 0):.1f}%")
    print("=" * 60)

    return 0


def main() -> int:
    """Main entry point."""
    try:
        args = parse_args()
        validate_args(args)

        if args.experiment_id:
            return run_controlled_experiment_pipeline(args)
        elif args.eval_only:
            return run_eval_only_pipeline(args)
        else:
            return run_training_pipeline(args)

    except FileNotFoundError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    except FrozenTestError as e:
        # 3 means "refused to touch the frozen test"; no other path of this CLI returns it.
        print(f"ERROR: {e}", file=sys.stderr)
        return 3
    except ValueError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    except RuntimeError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 4
    except KeyboardInterrupt:
        print("\nInterrupted by user")
        return 130
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
