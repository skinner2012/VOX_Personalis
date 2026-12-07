"""Text-location guard: refuse to write prompt or transcript text where git could track it.

Why: the author's prompts and transcripts must never reach the repository (S3-M1 T1, author
2026-11-30 and 2026-12-02). Text-bearing files live outside the working tree or under the
ignored ``out/``. Every subcommand that writes one calls ``check_text_output`` first and exits 1
when it returns a message.

How: ask git itself. Find the nearest existing ancestor of the output path (the file and even its
directory may not exist yet), ask git for that directory's repository, and run
``git check-ignore`` on the path. A path outside any repository is allowed; inside one it must
be ignored. If git cannot answer, the path is refused, because "could not prove it is safe" is
not "safe".
"""

import subprocess
from pathlib import Path


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Run git in ``cwd`` and capture its output; never raises on a non-zero exit."""
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True)


def check_text_output(path: str | Path) -> str | None:
    """Return None if ``path`` may hold text, else a message saying why not.

    Allowed: a path outside any git repository, or inside one but ignored by git.
    """
    # resolve() makes the answer independent of the current directory and of symlinks
    # (e.g. macOS /var -> /private/var), so inside/outside is judged on real locations.
    target = Path(path).expanduser().resolve()
    # The output file or its directory may not exist yet; git needs an existing directory.
    anchor = target.parent
    while not anchor.exists():
        anchor = anchor.parent
    if not anchor.is_dir():
        anchor = anchor.parent

    try:
        top = _git(anchor, "rev-parse", "--show-toplevel")
    except OSError as exc:  # git missing: cannot prove the path is safe
        return f"cannot run git to check {target}: {exc}"
    if top.returncode != 0:
        return None  # not inside a git repository, so nothing can track it

    # check-ignore exit codes: 0 = ignored, 1 = not ignored, other = error (fail closed).
    result = _git(anchor, "check-ignore", "-q", "--", str(target))
    if result.returncode == 0:
        return None
    if result.returncode == 1:
        return (
            f"refusing to write text to {target}: it is inside the working tree at "
            f"{top.stdout.strip()} and not ignored by git (use a path outside it or under out/)"
        )
    return f"git check-ignore failed for {target}: {result.stderr.strip()}"
