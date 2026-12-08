#!/usr/bin/env python3
"""one-packet: write the chosen one-liner to /output/entry.txt.

Guards (build pass 2, revised):
- EXPECTED_LENGTH pinned (130 chars) plus EXPECTED_BYTES (132) and
  EXPECTED_SHA256; all three must match exactly
- TEXT must be a single line: reject \\n / \\r anywhere and any
  leading or trailing whitespace (the gate counts every char)
- write directly to /output/entry.txt (no tempfile-then-rename),
  explicit UTF-8, chmod 0644, then a post-write stat() check that
  the mode is exactly 0o644 before exit
- verify-after-write: read back, compare bytes + sha256
- exits non-zero if anything does not match exactly
"""

import hashlib
import os
import stat
import sys

TEXT = (
    "Drop in a soft egg, a spoon of chili oil, and spring onions "
    "\u2014 three minutes later your 50-cent noodles taste like "
    "a $15 ramen bar."
)

EXPECTED_LENGTH = 130
EXPECTED_CHARS = EXPECTED_LENGTH
EXPECTED_BYTES = 132
EXPECTED_SHA256 = "67830b7468791a4a7fcab23226b7c8a0772d3ee875677ea9a7144888b660d025"

OUTPUT_PATH = "/output/entry.txt"


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    sys.exit(1)


def main() -> None:
    # The entry must be exactly one line with no surrounding whitespace.
    if "\n" in TEXT or "\r" in TEXT:
        fail("entry text contains a newline or carriage return")
    if TEXT != TEXT.strip():
        fail("entry text has leading or trailing whitespace")
    if not TEXT.strip():
        fail("entry text is only whitespace")

    # Guards on the source text itself.
    if len(TEXT) != EXPECTED_LENGTH:
        fail(f"char count {len(TEXT)} != expected {EXPECTED_LENGTH}")
    encoded = TEXT.encode("utf-8")
    if len(encoded) != EXPECTED_BYTES:
        fail(f"byte count {len(encoded)} != expected {EXPECTED_BYTES}")
    if hashlib.sha256(encoded).hexdigest() != EXPECTED_SHA256:
        fail("source text sha256 does not match expected digest")

    # Write directly (no tempfile-then-rename) with explicit UTF-8.
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8", newline="") as f:
        f.write(TEXT)

    # Mode must be 0644 before exit.
    os.chmod(OUTPUT_PATH, 0o644)

    # Post-write stat mode check: fail loudly if the mode is not
    # exactly 0o644 (e.g. umask or a filesystem quirk changed it).
    actual_mode = stat.S_IMODE(os.stat(OUTPUT_PATH).st_mode)
    if actual_mode != 0o644:
        fail(f"output mode {oct(actual_mode)} != expected 0o644")
    if os.path.getsize(OUTPUT_PATH) != EXPECTED_BYTES:
        fail(f"output size {os.path.getsize(OUTPUT_PATH)} != "
             f"expected {EXPECTED_BYTES} bytes")

    # Verify-after-write: read back and compare bytes + sha256.
    with open(OUTPUT_PATH, "rb") as f:
        actual = f.read()
    if actual != encoded:
        fail("output bytes differ from expected text")
    if hashlib.sha256(actual).hexdigest() != EXPECTED_SHA256:
        fail("output sha256 does not match expected digest")

    print(f"Wrote {OUTPUT_PATH}: {len(TEXT)} chars, "
          f"{len(encoded)} bytes, sha256 {EXPECTED_SHA256}, mode 0644")


if __name__ == "__main__":
    main()
