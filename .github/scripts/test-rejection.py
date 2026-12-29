#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Local controls for the CI rejection check. No compiler or Bazel required."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CHECK = Path(__file__).with_name("check-rejection.py")
# Verbatim verifier diagnostic from source run 51389030328. Only the Bazel
# envelope here is synthetic. Keep its variable paths and timing out of the golden.
REPORT = CHECK.with_name("unravel-rejected.stderr").read_text(encoding="utf-8")
TARGET = "//examples/unravel_rejected:unravel_rejected"
ACTION = (
    "ERROR: /tmp/test checkout/rattle/examples/unravel_rejected/BUILD.bazel:6:14: "
    f"Checking the theorem of {TARGET} failed: (Exit 1): rattle failed: "
    f"error executing RattleTheorem command (from _binary rule target {TARGET}) "
    "bazel-out/k8-fastbuild/bin/rattle theorem --crate-name unravel_rejected\n"
)
FAILED = f"Target {TARGET} failed to build\n"
END = "ERROR: Build did NOT complete successfully\n"
LOG = ACTION + "\n" + REPORT + "INFO: Found 1 target...\n" + FAILED + END


class RejectionTest(unittest.TestCase):
    def check(self, log, status=1, *, accept=False):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rejected.log"
            path.write_bytes(log.encode())
            run = subprocess.run(
                [sys.executable, CHECK, str(status), path], capture_output=True, text=True,
            )
        self.assertEqual(run.returncode, 0 if accept else 1, run.stderr)
        if not accept:
            self.assertIn("rejection check:", run.stderr)

    def test_expected_failure(self):
        self.check(LOG, accept=True)
        self.check(LOG.replace(END, "INFO: 1 process: 1 internal.\n" + END), accept=True)

    def test_wrong_exit(self):
        for code in (0, 8, 124, 137):
            with self.subTest(status=code):
                self.check(LOG, code)

    def test_unrelated_or_misleading_failure(self):
        goal = "    goal returns, line 7 : ⟦result ≡ 43⟧ where result = 42\n"
        for original, replacement in [
            ("(Exit 1)", "(Exit 2)"),
            ("RattleTheorem", "RattleTyping"),
            ("--crate-name unravel_rejected", "--crate-name other"),
            ("k8-fastbuild/bin/", "k8-fastbuild\nfailed\n/bin/"),
            ("/rattle theorem", "/rattle typing"),
            ("INFO: Found 1 target...", "INFO: Found 2 targets..."),
            (ACTION, "found 1 error\n" + ACTION),
            (ACTION, ACTION.split("bazel-out/")[0] + "\n"),
            (TARGET, "//examples/other:other"),
            ("unravel_rejected/src/main.u", "other/src/main.u"),
            ("error: `main`", "error: `other`"),
            ("result ≡ 43", "result ≡ 44"),
            ("where result = 42", "where result = 41"),
            ("the goal does not follow.", "no proof was found."),
            (goal, ""),  # Leaves the main-returns-goal suggestion intact.
            (REPORT, "out of memory\n"),
            (REPORT, "error: unrelated failure\n" + REPORT),
            (REPORT, REPORT * 2),
            ("found 1 error\n", ""),
            (FAILED, ""),
            (END, "INFO: Build completed successfully\n"),
        ]:
            with self.subTest(change=replacement):
                self.assertIn(original, LOG)
                self.check(LOG.replace(original, replacement))

    def test_incomplete_output(self):
        for fragment in (
            "", REPORT, LOG.split("where result")[0], ACTION + REPORT,
            LOG.removesuffix(END), LOG[:-1], LOG + "fatal: interrupted\n",
        ):
            with self.subTest(length=len(fragment)):
                self.check(fragment)


if __name__ == "__main__":
    unittest.main()
