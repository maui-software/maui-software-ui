"""Run the EXE-07 spike checks against the plain script or a PyInstaller bundle.

Usage::

    python run_checks.py python spike_app.py      # unfrozen baseline
    python run_checks.py dist/spike_app/spike_app # onedir bundle
    python run_checks.py dist/spike_app_onefile   # onefile bundle

Set SPIKE_NO_FREEZE_SUPPORT=1 to build-test the app without freeze_support (PAR-06).
Prints one JSON report with checks 1 to 6 and exits 1 if any check fails.
"""

import json
import os
import subprocess
import sys
import tempfile
import time

import psutil

TIMEOUT_S = 600


def _run(cmd, mode, workdir):
    env = dict(os.environ, SPIKE_WORKDIR=workdir)
    t0 = time.perf_counter()
    proc = subprocess.run(
        [*cmd, mode, workdir],
        env=env,
        capture_output=True,
        text=True,
        timeout=TIMEOUT_S,
        check=False,
    )
    return proc, round(time.perf_counter() - t0, 1)


def check_orphans(cmd):
    """Check 6: kill the app hard; its workers must not outlive it."""
    with tempfile.TemporaryDirectory() as workdir:
        proc, _ = _run(cmd, "orphan", workdir)
        pids_file = os.path.join(workdir, "pids.json")
        if not os.path.exists(pids_file):
            return {
                "check6_workers_die_with_parent": False,
                "check6_error": "the app died before starting its workers",
                "check6_stderr_tail": proc.stderr[-1500:],
            }
        with open(pids_file, encoding="utf-8") as fh:
            pids = json.load(fh)
        deadline = time.time() + 60
        alive = pids
        while time.time() < deadline:
            alive = [p for p in pids if psutil.pid_exists(p)]
            if not alive:
                break
            time.sleep(1)
        waited = round(60 - max(0.0, deadline - time.time()), 1)
        for pid in alive:  # do not leave them behind after the test
            try:
                psutil.Process(pid).kill()
            except psutil.NoSuchProcess:
                pass
        return {"check6_workers_die_with_parent": not alive, "check6_seconds": waited}


def main():
    """Entry point."""
    cmd = sys.argv[1:]
    with tempfile.TemporaryDirectory() as workdir:
        proc, elapsed = _run(cmd, "checks", workdir)
    last = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else "{}"
    try:
        report = json.loads(last)
    except json.JSONDecodeError:
        report = {}
    report["returncode"] = proc.returncode
    report["checks_total_s"] = elapsed
    if proc.returncode != 0 or not report:
        report["stderr_tail"] = proc.stderr[-3000:]
    report.update(check_orphans(cmd))
    print(json.dumps(report, indent=2))
    keys = [k for k in report if k.startswith("check") and isinstance(report[k], bool)]
    ok = len(keys) >= 7 and all(report[k] for k in keys)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
