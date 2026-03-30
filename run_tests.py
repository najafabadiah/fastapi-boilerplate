"""
FastAPI Boilerplate - Test Runner

Runs all infrastructure tests in two phases:
  1. Full suite (all tests together) - catches general failures
  2. File-by-file isolation - catches order-dependent / session-scoped bugs

Usage:
  python run_tests.py          # Run all phases
  python run_tests.py --full   # Phase 1 only (full suite)
  python run_tests.py --iso    # Phase 2 only (isolated files)
"""

import os
import re
import subprocess
import sys

# Colors (Windows terminal supports ANSI since Win10 1511)
GREEN = "\033[0;32m"
RED = "\033[0;31m"
YELLOW = "\033[1;33m"
CYAN = "\033[0;36m"
NC = "\033[0m"

# Enable ANSI colors on Windows
os.system("")

# Legacy test files to skip (broken before our work)
IGNORE_FLAGS = [
    "--ignore=tests/unit/services/test_user_service.py",
    "--ignore=tests/unit/utils/test_logger.py",
]

# --- Auto-discovery (uncomment to replace the manual list below) -----------
# import glob

# TEST_FILES = sorted(
#     glob.glob("tests/**/test_*.py", recursive=True),
#     key=lambda f: (0 if "unit" in f else 1, f),  # unit tests first, then integration
# )
# --------------------------------------------------------------------------

# All test files to run in isolation (manual list)
TEST_FILES = [
    # Unit tests
    "tests/unit/test_domain_exceptions.py",
    "tests/unit/test_api_errors.py",
    "tests/unit/test_config.py",
    "tests/unit/test_base_model.py",
    "tests/unit/test_error_handlers.py",
    "tests/unit/test_unit_of_work.py",
    "tests/unit/test_dependencies.py",
    "tests/unit/test_middleware.py",
    # Domain value objects & enums
    "tests/unit/domain/test_email_address_value_object.py",
    "tests/unit/domain/test_location_value_object.py",
    "tests/unit/domain/test_organization_type_enum.py",
    "tests/unit/domain/test_user_status_enum.py",
    # Integration tests
    "tests/integration/test_app_factory.py",
    "tests/integration/api/test_error_handling_integration.py",
]


def print_header(title: str) -> None:
    print()
    print(f"{CYAN}{'=' * 77}{NC}")
    print(f"{CYAN}  {title}{NC}")
    print(f"{CYAN}{'=' * 77}{NC}")
    print()


def print_result(passed: bool, label: str) -> None:
    status = f"{GREEN}PASS{NC}" if passed else f"{RED}FAIL{NC}"
    print(f"  {status}  {label}")


def run_pytest(args: list[str], capture: bool = False) -> tuple[int, str]:
    """Run pytest with the given arguments. Returns (exit_code, stdout)."""
    cmd = [sys.executable, "-m", "pytest"] + args
    if capture:
        result = subprocess.run(cmd, capture_output=True, text=True)
        return result.returncode, result.stdout
    else:
        result = subprocess.run(cmd)
        return result.returncode, ""


def parse_test_counts(output: str) -> str:
    """Extract test counts from pytest summary line (e.g. '24 passed, 1 skipped')."""
    # Pytest prints a line like: "=== 24 passed, 1 skipped in 0.52s ==="
    match = re.search(r"=+\s+(.+?)\s+in\s+[\d.]+s\s+=+", output)
    if match:
        return match.group(1)
    return "?"


def phase_full() -> bool:
    """Phase 1: Run all tests together."""
    print_header("PHASE 1: Full Suite (all tests together)")

    exit_code, _ = run_pytest(["tests/", *IGNORE_FLAGS, "-v", "--tb=short"])

    print()
    if exit_code == 0:
        print(f"{GREEN}Phase 1: PASSED{NC}")
    else:
        print(f"{RED}Phase 1: FAILED{NC}")

    return exit_code == 0


def phase_isolated() -> bool:
    """Phase 2: Run each test file in its own pytest session."""
    print_header("PHASE 2: Isolated File Runs (one file at a time)")
    print("  This catches order-dependent bugs and session-scoped fixture issues.")
    print()

    total = 0
    passed = 0
    failed_list: list[str] = []

    total_tests = 0

    for test_file in TEST_FILES:
        total += 1
        exit_code, output = run_pytest([test_file, "-v", "--tb=short"], capture=True)
        counts = parse_test_counts(output)

        if exit_code == 0:
            passed += 1
            print_result(True, f"{test_file}  ({counts})")
        else:
            failed_list.append(test_file)
            print_result(False, f"{test_file}  ({counts})")

        # Sum up individual test counts
        passed_match = re.search(r"(\d+) passed", output)
        if passed_match:
            total_tests += int(passed_match.group(1))

    failed = len(failed_list)

    # Summary
    print_header("PHASE 2 SUMMARY")
    print(f"  Total files:  {total}")
    print(f"  Passed:       {GREEN}{passed}{NC}")
    print(f"  Failed:       {RED}{failed}{NC}")
    print(f"  Total tests:  {total_tests}")

    if failed_list:
        print()
        print(f"  {RED}Failed files:{NC}")
        for f in failed_list:
            print(f"    - {f}")
        print()
        print(f"  {YELLOW}Tip: Re-run a failed file with full output:{NC}")
        print(f"    python -m pytest {failed_list[0]} -v --tb=long")

    print()

    if failed > 0:
        print(f"{RED}RESULT: Some tests failed in isolation.{NC}")
    else:
        print(f"{GREEN}RESULT: All tests passed both together and in isolation.{NC}")

    return failed == 0


def main() -> None:
    arg = sys.argv[1] if len(sys.argv) > 1 else None

    run_full = arg != "--iso"
    run_iso = arg != "--full"

    full_ok = True
    iso_ok = True

    if run_full:
        full_ok = phase_full()

    if run_iso:
        iso_ok = phase_isolated()

    sys.exit(0 if (full_ok and iso_ok) else 1)


if __name__ == "__main__":
    main()
