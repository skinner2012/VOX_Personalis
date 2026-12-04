"""Make a local, hash-verified copy of a dataset manifest (S3-M0 T3).

The Dataset v1 audio has moved since its manifest was written, so the manifest's
``audio_path_resolved`` column points at paths that no longer exist. This tool checks that the
manifest and the audio at its new location are byte-identical to what was recorded, then writes
a copy whose only change is ``audio_path_resolved``. The original manifest and the Stage 1
loaders stay untouched, so the 34.05% result keeps its provenance.

Run as ``python -m scripts.dataset_versioning.localize``. On any mismatch it exits 1 and writes
nothing, so a half-verified copy can never be mistaken for a good one.
"""

import argparse
import json
import sys
from pathlib import Path

import pandas as pd  # type: ignore[import-untyped]

from .hashing import compute_audio_sha256


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Verify a manifest and localize its audio paths.")
    p.add_argument("--manifest", required=True, help="Original manifest CSV")
    p.add_argument("--audio_dir", required=True, help="Directory that now holds the audio")
    p.add_argument("--out", required=True, help="Path of the local manifest copy to write")
    p.add_argument("--expect_manifest_sha256", required=True, help="sha256 of the manifest file")
    p.add_argument(
        "--frozen_test",
        default=None,
        help="Frozen test list CSV with a pair_sha256 column",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    manifest_path = Path(args.manifest)
    audio_dir = Path(args.audio_dir)
    out_path = Path(args.out)

    # Hash the manifest first: if it is not the expected file, nothing else is worth checking.
    # compute_audio_sha256 is a plain streaming file hash, so it serves for any file.
    actual = compute_audio_sha256(manifest_path)
    if actual is None:
        print(f"Cannot read manifest: {manifest_path.name}", file=sys.stderr)
        return 1
    if actual != args.expect_manifest_sha256.lower():
        print("Manifest sha256 does not match --expect_manifest_sha256", file=sys.stderr)
        return 1

    # Read everything as text and keep empty strings: pandas would otherwise turn unknown
    # columns into floats/NaN and the copy would no longer match the original.
    df = pd.read_csv(manifest_path, dtype=str, keep_default_na=False)
    # audio_relpath exists only in Dataset v2 (one directory per session); v1 has flat files.
    path_col = "audio_relpath" if "audio_relpath" in df.columns else "file_name"
    missing = {"split", "audio_sha256", "audio_path_resolved", path_col} - set(df.columns)
    if missing:
        print(f"Manifest is missing columns: {sorted(missing)}", file=sys.stderr)
        return 1

    resolved: list[str] = []
    mismatches = 0
    for _, row in df.iterrows():
        path = audio_dir / row[path_col]
        # A missing file makes compute_audio_sha256 return None, which never equals a hash.
        if compute_audio_sha256(path) != row["audio_sha256"]:
            mismatches += 1
        resolved.append(str(path))

    frozen_sha: str | None = None
    frozen_matches: bool | None = None
    if args.frozen_test is not None:
        frozen_sha = compute_audio_sha256(Path(args.frozen_test))
        if frozen_sha is None or "pair_sha256" not in df.columns:
            print("Cannot compare with the frozen test list", file=sys.stderr)
            return 1
        frozen = pd.read_csv(args.frozen_test, dtype=str, keep_default_na=False)
        if "pair_sha256" not in frozen.columns:
            print("Frozen test list has no pair_sha256 column", file=sys.stderr)
            return 1
        test_pairs = set(df.loc[df["split"] == "test", "pair_sha256"])
        frozen_matches = test_pairs == set(frozen["pair_sha256"])
        if not frozen_matches:
            mismatches += 1

    if mismatches:
        print(f"{mismatches} mismatch(es); nothing written", file=sys.stderr)
        return 1

    local = df.copy()
    local["audio_path_resolved"] = resolved
    # The check file records hashes and counts only, never a filesystem path.
    check = {
        "source_manifest_sha256": actual,
        "clips_per_split": {k: int(v) for k, v in df["split"].value_counts().items()},
        "n_verified": len(df),
        "n_mismatches": 0,
        "frozen_test_sha256": frozen_sha,
        "frozen_test_matches": frozen_matches,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    local.to_csv(out_path, index=False)
    out_path.with_name(out_path.name + ".check.json").write_text(
        json.dumps(check, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Verified {len(df)} clips; wrote {out_path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
