"""CLI for S1-M7 feedback-driven fine-tuning pipeline.

``--no_corrections`` (S3-M0 T11) trains from the original train split alone, with no
correction scanned, merged or marked. Everything after the training table is built is the
same code path S1-M7 batch 2 ran, so the with/without comparison differs only in the data.
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m feedback_finetune",
        description="VOX Personalis S1-M7: Feedback Loop Fine-Tuning",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Example:
  python -m feedback_finetune \\
    --feedback_dir ./out/feedback \\
    --original_manifest ./out/dataset_v1/.../dataset_v1_manifest.csv \\
    --output_dir ./out/feedback_finetune \\
    --model small.en --lora_rank 16 \\
    --device cpu --verbose
""",
    )

    # Required
    parser.add_argument(
        "--feedback_dir",
        default=None,
        help="Directory containing correction subdirectories (required unless --no_corrections)",
    )
    parser.add_argument(
        "--original_manifest", required=True, help="Path to original dataset_v1_manifest.csv"
    )
    parser.add_argument(
        "--output_dir", required=True, help="Root output directory for batch results"
    )

    # Model
    parser.add_argument(
        "--model", default="small.en", help="Base model shorthand (default: small.en)"
    )
    parser.add_argument(
        "--checkpoint_path",
        default=None,
        help="Path to LoRA checkpoint for continued training (default: fresh LoRA)",
    )
    parser.add_argument("--lora_rank", type=int, default=16, help="LoRA rank (default: 16)")
    parser.add_argument("--dropout", type=float, default=0.1, help="LoRA dropout (default: 0.1)")
    parser.add_argument("--device", default="cpu", help="Device: cpu, mps, cuda (default: cpu)")

    # Training
    parser.add_argument(
        "--batch_size", type=int, default=4, help="Per-device batch size (default: 4)"
    )
    parser.add_argument("--epochs", type=int, default=3, help="Max training epochs (default: 3)")
    parser.add_argument("--lr", type=float, default=1e-4, help="Learning rate (default: 1e-4)")

    # Corrections
    parser.add_argument(
        "--include_consumed",
        action="store_true",
        help="Include previously consumed corrections in training",
    )

    parser.add_argument(
        "--no_corrections",
        action="store_true",
        help="Train on the original train split only; no correction is scanned or marked",
    )

    # Misc
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")

    args = parser.parse_args()
    # argparse cannot express "required unless the flag is set", so check it here.
    if args.feedback_dir is None and not args.no_corrections:
        parser.error("--feedback_dir is required unless --no_corrections is set")
    # The flag never scans, so "include consumed" would be silently ignored; fail loudly.
    if args.no_corrections and args.include_consumed:
        parser.error("--no_corrections cannot be combined with --include_consumed")
    return args


def main() -> None:
    args = parse_args()

    feedback_dir = Path(args.feedback_dir) if args.feedback_dir else None
    original_manifest_path = Path(args.original_manifest)
    output_root = Path(args.output_dir)

    # Validate inputs before heavy imports
    if not original_manifest_path.exists():
        print(f"[error] Original manifest not found: {original_manifest_path}", file=sys.stderr)
        sys.exit(1)

    # Heavy imports deferred until after validation
    from fine_tuning.data import load_manifest

    from feedback_finetune.manifest import (
        build_training_table,
        mark_consumed,
    )

    # ------------------------------------------------------------------
    # Step 1: Load original manifests and build the training table
    # ------------------------------------------------------------------
    print("[M7]  Loading original training and validation manifests...")
    original_train_df = load_manifest(original_manifest_path, "train")
    original_val_df = load_manifest(original_manifest_path, "val")
    print(f"[M7]  Original train: {len(original_train_df)} samples")
    print(f"[M7]  Original val:   {len(original_val_df)} samples")

    scan_label = "all" if args.include_consumed else "pending"
    if args.no_corrections:
        print("[M7]  --no_corrections: training on the original train split only")
    else:
        print(f"[M7]  Scanning {feedback_dir} for {scan_label} corrections...")
    merged_df, pending = build_training_table(
        original_train_df,
        feedback_dir,
        include_consumed=args.include_consumed,
        no_corrections=args.no_corrections,
    )
    if not args.no_corrections and not pending:
        print(f"[M7]  No {scan_label} corrections found — exiting.")
        sys.exit(0)
    # Counted from the table, not from `pending`, because rows with unreadable audio are
    # dropped while building it; the flag case gives 0 by construction.
    n_corrections = len(merged_df) - len(original_train_df)
    print(f"[M7]  Corrections:    {n_corrections} rows")
    print(f"[M7]  Merged train:   {len(merged_df)} samples")

    # ------------------------------------------------------------------
    # Step 2: Set up batch output directory
    # ------------------------------------------------------------------
    batch_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    batch_dir = output_root / f"batch_{batch_id}"
    batch_dir.mkdir(parents=True, exist_ok=True)
    print(f"[M7]  Batch directory: {batch_dir}")

    merged_csv = batch_dir / "merged_manifest.csv"
    merged_df.to_csv(merged_csv, index=False)
    print(f"[M7]  Saved merged manifest → {merged_csv}")

    # ------------------------------------------------------------------
    # Step 4: Set up model
    # ------------------------------------------------------------------
    if args.checkpoint_path:
        from fine_tuning.models import load_checkpoint

        checkpoint_path = Path(args.checkpoint_path)
        if not checkpoint_path.exists():
            print(f"[error] Checkpoint not found: {checkpoint_path}", file=sys.stderr)
            sys.exit(1)
        print(f"[M7]  Loading checkpoint from {checkpoint_path} for continued training...")
        model, processor, actual_device = load_checkpoint(
            checkpoint_path=str(checkpoint_path),
            base_model_name=args.model,
            device=args.device,
            for_training=True,
        )
        training_mode = "continued from checkpoint"
    else:
        from fine_tuning.models import setup_model_and_processor

        print(f"[M7]  Loading {args.model} + fresh LoRA r={args.lora_rank}...")
        model, processor, actual_device = setup_model_and_processor(
            model_name=args.model,
            lora_rank=args.lora_rank,
            device=args.device,
            lora_dropout=args.dropout,
        )
        training_mode = "fresh LoRA from base model"

    # ------------------------------------------------------------------
    # Step 5: Prepare datasets
    # ------------------------------------------------------------------
    from baseline_eval.normalization import create_normalizer
    from fine_tuning.data import create_hf_dataset, prepare_dataset

    normalizer = create_normalizer(version=2)

    print("[M7]  Preparing training dataset...")
    train_hf = create_hf_dataset(merged_df)
    train_ds = prepare_dataset(train_hf, processor, normalizer, verbose=args.verbose)

    print("[M7]  Preparing validation dataset...")
    val_hf = create_hf_dataset(original_val_df)
    val_ds = prepare_dataset(val_hf, processor, normalizer, verbose=args.verbose)

    # ------------------------------------------------------------------
    # Step 6: Train
    # ------------------------------------------------------------------
    from fine_tuning.training import TrainingConfig, save_checkpoint, train_model

    config = TrainingConfig(
        output_dir=str(batch_dir / "trainer"),
        epochs=args.epochs,
        batch_size=args.batch_size,
        learning_rate=args.lr,
        device=actual_device,
        disable_tqdm=not args.verbose,
    )

    print("[M7]  Starting fine-tuning...")
    model, training_metrics = train_model(
        model=model,
        processor=processor,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        normalizer=normalizer,
        config=config,
        verbose=args.verbose,
    )

    training_metrics_path = batch_dir / "training_metrics.json"
    with training_metrics_path.open("w") as f:
        json.dump(training_metrics, f, indent=2, default=str)

    # ------------------------------------------------------------------
    # Step 7: Save checkpoint
    # ------------------------------------------------------------------
    print("[M7]  Saving checkpoint...")
    checkpoint_dir = save_checkpoint(
        model=model,
        processor=processor,
        output_dir=batch_dir,
        training_config={
            "model": args.model,
            "lora_rank": args.lora_rank,
            "dropout": args.dropout,
            "batch_size": args.batch_size,
            "epochs": args.epochs,
            "lr": args.lr,
            "n_corrections": n_corrections,
            "n_original": len(original_train_df),
            "batch_id": batch_id,
            "training_mode": training_mode,
            "source_checkpoint": args.checkpoint_path,
        },
    )
    print(f"[M7]  Checkpoint saved → {checkpoint_dir}")

    # ------------------------------------------------------------------
    # Step 8: Evaluate on val set
    # ------------------------------------------------------------------
    from fine_tuning.evaluation import run_full_evaluation

    print("[M7]  Running evaluation on val set...")
    # v2 baseline: Val WER 44.02% (from S1-M5 capacity scaling run)
    baseline_metrics = {"aggregate": {"val": {"wer": 0.4402}}}
    predictions_df, eval_metrics = run_full_evaluation(
        model=model,
        processor=processor,
        manifest_df=original_val_df,
        prepared_dataset=val_ds,
        normalizer=normalizer,
        baseline_metrics=baseline_metrics,
        split="val",
        device=actual_device,
        verbose=args.verbose,
        temperature=0.0,
    )

    predictions_csv = batch_dir / "predictions.csv"
    predictions_df.to_csv(predictions_csv, index=False)

    eval_metrics_path = batch_dir / "metrics.json"
    with eval_metrics_path.open("w") as f:
        json.dump(eval_metrics, f, indent=2, default=str)

    new_wer = eval_metrics.get("aggregate", {}).get("wer", 0)
    print(f"[M7]  Val WER: {new_wer:.2%}  (v2 baseline: 44.02%)")

    # ------------------------------------------------------------------
    # Step 9: Mark corrections consumed
    # ------------------------------------------------------------------
    improved = eval_metrics.get("comparison", {}).get("improved", False)
    eval_status = "improved" if improved else "not_improved"
    mark_consumed(
        correction_dirs=pending,
        batch_id=batch_id,
        output_checkpoint=str(checkpoint_dir),
        eval_status=eval_status,
    )
    print(f"[M7]  Marked {len(pending)} correction(s) as consumed (eval_status={eval_status})")

    # ------------------------------------------------------------------
    # Step 10: Comparison report
    # ------------------------------------------------------------------
    _write_comparison_report(
        batch_dir, eval_metrics, n_corrections, len(original_train_df), training_mode
    )

    print(f"\n[M7]  Done. Results in {batch_dir}")


def _write_comparison_report(
    batch_dir: Path,
    eval_metrics: dict,
    n_corrections: int,
    n_original: int,
    training_mode: str = "fresh LoRA from base model",
) -> None:
    """Generate a markdown comparison report."""
    agg = eval_metrics.get("aggregate", {})
    cmp = eval_metrics.get("comparison", {})

    v2_wer = float(cmp.get("baseline_wer", 0.4402))
    new_wer = float(agg.get("wer", 0))
    abs_improvement = v2_wer - new_wer
    rel_improvement = float(cmp.get("relative_improvement_pct", 0))
    improved = bool(cmp.get("improved", False))

    report = f"""# S1-M7 Feedback Fine-Tuning — Comparison Report

## Training Data

| Source | Samples |
| --- | --- |
| Original train | {n_original} |
| Corrections | {n_corrections} |
| **Total** | **{n_original + n_corrections}** |

## Val WER Comparison

| Model | Val WER |
| --- | --- |
| v2 (baseline) | {v2_wer:.2%} |
| v2 + corrections | {new_wer:.2%} |

**Absolute improvement:** {abs_improvement:+.2%}
**Relative improvement:** {rel_improvement:+.1f}%
**Result:** {"Improved ✓" if improved else "Not improved ✗"}

## Notes

- Training mode: {training_mode}
- Merged original train + corrections to prevent catastrophic forgetting
- textnorm\\_v2 applied to all transcripts during training and evaluation
"""

    report_path = batch_dir / "comparison_report.md"
    with report_path.open("w", encoding="utf-8") as f:
        f.write(report)
    print(f"[M7]  Comparison report → {report_path}")
