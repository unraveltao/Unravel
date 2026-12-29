#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Accept only the known false postcondition in the manual negative target."""

from pathlib import Path
import re
import sys


TARGET = "//examples/unravel_rejected:unravel_rejected"

# Bazel 9.3.1 with redirected output. Ignore variable paths, arguments and
# timing, but tie the diagnostic to the one failing action and build result.
ACTION = re.compile(
    r"^ERROR: (?:.*/)?examples/unravel_rejected/BUILD\.bazel:[0-9]+:[0-9]+: "
    rf"Checking the theorem of {TARGET} failed: \(Exit 1\): rattle failed: "
    rf"error executing RattleTheorem command \(from _binary rule target {TARGET}\) "
    r"bazel-out/[^/\s]+/bin/rattle theorem --crate-name unravel_rejected(?: .*)?\n"
    r"\n?(?:Use --sandbox_debug .*\n)?\Z",
    re.MULTILINE,
)
SUMMARY = re.compile(
    r"(?:INFO: Found 1 target\.\.\.\n)?"
    rf"Target {TARGET} failed to build\n"
    r"(?:Use --verbose_failures .*\n)?"
    r"(?:INFO: Elapsed time: .*\n)?"
    r"(?:INFO: [0-9]+ process(?:es)?: .*\n)?"
    r"ERROR: Build did NOT complete successfully\n"
)


def reject(reason):
    sys.exit(f"rejection check: {reason}")


def check(status, log):
    if status == "0":
        reject("Bazel built the example with a false postcondition.")
    if status != "1":
        reject(f"expected Bazel build failure (1), got {status}.")

    # Match the whole diagnostic, including the source, result and error count.
    # Separate matches could come from different errors or a suggested proof.
    expected = Path(__file__).with_name("unravel-rejected.stderr").read_text(encoding="utf-8")
    before, report, after = log.partition(expected)
    if not report:
        reject("expected the complete main diagnostic for result ≡ 43 with result = 42.")

    action = ACTION.search(before)
    if not action:
        reject(f"expected a RattleTheorem failure (exit 1) for {TARGET}.")
    if any(
        line.lstrip().startswith(("error:", "ERROR:", "found ", "goal ", "Target ", "INFO: Build "))
        for line in before[:action.start()].splitlines()
    ):
        reject("unexpected error or build result before the theorem failure.")
    if not SUMMARY.fullmatch(after):
        reject("missing or conflicting final Bazel failure evidence.")


if __name__ == "__main__":
    status, path = sys.argv[1:]
    try:
        check(status, Path(path).read_bytes().decode("utf-8"))
    except (OSError, UnicodeError) as error:
        reject(f"cannot read the evidence ({error}).")
