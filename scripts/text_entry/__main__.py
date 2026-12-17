"""Entry point: python -m scripts.text_entry

A relative import, unlike the other packages: on the MacBook Pro this package runs with the
system python3 from the repository root (T4, T10), where ``text_entry`` is not installed and
``scripts`` is only a directory on the path.
"""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
