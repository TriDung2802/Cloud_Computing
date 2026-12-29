"""Kiem tra khong co thong tin dang nhap AWS / secret ghi cung trong code (Week 4)."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCANNED_DIRS = ["backend", "step-functions", "frontend"]
PATTERNS = {
    "AWS access key id": re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"),
    "aws_secret_access_key": re.compile(r"aws_secret_access_key\s*[=:]", re.IGNORECASE),
    "aws_session_token": re.compile(r"aws_session_token\s*[=:]", re.IGNORECASE),
    "hard-coded QR_SECRET": re.compile(r"QR_SECRET\s*=\s*['\"]"),
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
}


def source_files():
    for folder in SCANNED_DIRS:
        base = ROOT / folder
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if path.is_file() and path.suffix in {".py", ".json", ".js", ".html", ".md", ".env", ".txt"}:
                yield path


def test_scanner_finds_files():
    assert any(True for _ in source_files())


@pytest.mark.parametrize("name", sorted(PATTERNS))
def test_no_credentials_in_source(name):
    pattern = PATTERNS[name]
    hits = [str(p.relative_to(ROOT)) for p in source_files()
            if pattern.search(p.read_text(encoding="utf-8", errors="ignore"))]
    assert hits == [], f"{name} found in: {hits}"
