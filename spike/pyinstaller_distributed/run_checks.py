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

# Per run; the no-freeze_support case can hang, so the workflow lowers it.
TIMEOUT_S = int(os.environ.get("SPIKE_TIMEOUT", "300"))


class Result:  # pylint: disable=too-few-public-methods
    """Outcome of one app run."""

    def __init__(self, stdout, stderr, returncode, timed_out, instances, elapsed):
        self.stdout, self.stderr, self.returncode = stdout, stderr, returncode
        self.timed_out, self.instances, self.elapsed = timed_out, instances, elapsed


def _kill_tree(pid):
    try:
        root = psutil.Process(pid)
        procs = root.children(recursive=True) + [root]
    except psutil.NoSuchProcess:
        return
    for proc in procs:
        try:
            proc.kill()
        except psutil.NoSuchProcess:
            pass
    psutil.wait_procs(procs, timeout=10)


def _run(cmd, mode, workdir):
    """Run the app once; on timeout, count its instances and kill the whole tree."""
    env = dict(os.environ, SPIKE_WORKDIR=workdir)
    t0 = time.perf_counter()
    with subprocess.Popen(
        [*cmd, mode, workdir], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    ) as proc:
        timed_out = False
        try:
            stdout, stderr = proc.communicate(timeout=TIMEOUT_S)
        except subprocess.TimeoutExpired:
            timed_out = True
            _kill_tree(proc.pid)
            stdout, stderr = proc.communicate()
    # Each process that reached the app's main() left a marker (see spike_app.py).
    instances = len([f for f in os.listdir(workdir) if f.startswith("main_started_")])
    return Result(stdout, stderr, proc.returncode, timed_out, instances, round(time.perf_counter() - t0, 1))


def check_orphans(cmd):
    """Check 6: kill the app hard; its workers must not outlive it."""
    with tempfile.TemporaryDirectory() as workdir:
        res = _run(cmd, "orphan", workdir)
        pids_file = os.path.join(workdir, "pids.json")
        if not os.path.exists(pids_file):
            return {
                "check6_workers_die_with_parent": False,
                "check6_error": "the app hung" if res.timed_out else "the app died before starting its workers",
                "check6_app_instances": res.instances,
                "check6_stderr_tail": res.stderr[-1500:],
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
        res = _run(cmd, "checks", workdir)
    last = res.stdout.strip().splitlines()[-1] if res.stdout.strip() else "{}"
    try:
        report = json.loads(last)
    except json.JSONDecodeError:
        report = {}
    if res.timed_out:
        report["check1_all_tasks"] = False
        report["hung_after_s"] = TIMEOUT_S
    report["app_instances"] = res.instances
    report["returncode"] = res.returncode
    report["checks_total_s"] = res.elapsed
    if res.returncode != 0 or not report:
        report["stderr_tail"] = res.stderr[-3000:]
    report.update(check_orphans(cmd))
    print(json.dumps(report, indent=2))
    keys = [k for k in report if k.startswith("check") and isinstance(report[k], bool)]
    ok = len(keys) >= 7 and all(report[k] for k in keys)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
