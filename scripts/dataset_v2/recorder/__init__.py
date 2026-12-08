"""Recording server and page for Dataset v2 (S3-M1 T5).

``session_store`` owns all session state on disk, ``app`` is the thin FastAPI layer over it,
``commands`` holds the ``record`` and ``close-session`` subcommands, and ``static/`` is the page.
"""
