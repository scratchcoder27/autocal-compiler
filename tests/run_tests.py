import argparse
import re
import subprocess
from sys import exit, executable
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMPILER = ROOT / "src" / "main.py"
CASES_DIR = ROOT / "tests" / "cases"

EXPECT_FAIL_RE = re.compile(r"//\s*EXPECT_FAIL:\s*(.+)")  # mathc expect fail comment
FLAGS_RE = re.compile(r"//\s*FLAGS:\s*(.+)")

GREEN, RED, YELLOW, RESET = "\033[32m", "\033[31m", "\033[33m", "\033[0m"


def strip_colors(text: str) -> str:
    return re.sub(r"\033\[[0-9;]*m", "", text)


def run_one(case: Path, tmp_dir: Path, verbose: bool) -> tuple[bool, str]:
    source = case.read_text(encoding="utf-8")
    match = EXPECT_FAIL_RE.search(source)
    flags_match = FLAGS_RE.search(source)
    extra_flags = flags_match.group(1).split() if flags_match else []
    expected_fail = (match.group(1).strip()) if match else None

    output_file = tmp_dir / (case.stem + ".txt")
    if output_file.exists():
        output_file.unlink()

    proc = subprocess.run(
        [executable, str(COMPILER), str(case), "-o", str(output_file), *extra_flags],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    combined = strip_colors(proc.stdout + proc.stderr)

    if expected_fail is None:
        if proc.returncode != 0:
            return (
                False,
                f"expected success, got error, exit code {proc.returncode}\n{combined}",
            )
        if not output_file.exists() or output_file.stat().st_size == 0:
            return False, "compiled, but no output file was produced"
        return True, combined

    if proc.returncode == 0:
        return (
            False,
            f"expected failure containing '{expected_fail}', but it compiled (huh)",
        )
    if expected_fail not in combined:
        return (
            False,
            f"failed, but not with expected message '{expected_fail}'\n{combined}",
        )
    return True, combined


def main() -> int:
    parser = argparse.ArgumentParser(description="Run AUTOCAL compiler tests")
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="show compiler output"
    )
    parser.add_argument(
        "-k", "--filter", default="", help="only run tests whose name contains this"
    )
    args = parser.parse_args()

    if not COMPILER.exists():
        print(f"{RED}Compiler not found at {COMPILER}{RESET}")
        return 2

    cases = sorted(p for p in CASES_DIR.glob("*.autoc") if args.filter in p.stem)
    if not cases:
        print(f"{YELLOW}No test cases matched in {CASES_DIR}{RESET}")
        return 2

    passed = 0
    failed = []

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        for case in cases:
            ok, detail = run_one(case, tmp_dir, args.verbose)
            label = "PASS" if ok else "FAIL"
            color = GREEN if ok else RED
            kind = (
                "(expect fail)"
                if EXPECT_FAIL_RE.search(case.read_text(encoding="utf-8"))
                else ""
            )
            print(f"{color}[{label}]{RESET} {case.stem:<28} {kind}")

            if ok:
                passed += 1
                if args.verbose:
                    print(detail.rstrip())
            else:
                failed.append(case.stem)
                print(f"       {detail.rstrip()}")

    total = len(cases)
    print()
    print(f"{passed}/{total} passed")
    if failed:
        print(f"{RED}Failed: {', '.join(failed)}{RESET}")
        return 1
    print(f"{GREEN}All tests passed{RESET}")
    return 0


if __name__ == "__main__":
    exit(main())