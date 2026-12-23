"""Spike EXE-07: can a PyInstaller bundle run maui's planned dask.distributed executor?

Not part of the UI. See maui-software review/12-plano.md (task R.1) and
review/11-execucao-distribuida.md (EXE-07). Run through run_checks.py.

Modes
-----
checks <workdir>
    Runs checks 1 to 5 in the bundle and prints one JSON line with the results.
orphan <workdir>
    Starts a cluster, writes the worker PIDs to <workdir>/pids.json, then kills
    itself hard. run_checks.py verifies that the workers die too (check 6).
"""

import json
import multiprocessing
import os
import signal
import sys
import time

N_WORKERS = 2
N_TASKS = 8


def _hard_kill(pid):
    """Kill a process the way the OOM killer would (TerminateProcess on Windows)."""
    sig = signal.SIGKILL if hasattr(signal, "SIGKILL") else signal.SIGTERM
    os.kill(pid, sig)


def make_wavs(workdir, n=N_TASKS, seconds=5, sr=48000):
    """Write n short synthetic WAV files (noise plus a tone) and return their paths."""
    import numpy as np
    from scipy.io import wavfile

    rng = np.random.default_rng(0)
    t = np.arange(seconds * sr) / sr
    paths = []
    for i in range(n):
        sig = 0.1 * rng.standard_normal(t.size) + 0.3 * np.sin(2 * np.pi * (1000 + 200 * i) * t)
        path = os.path.join(workdir, f"rec_{i:02d}.wav")
        wavfile.write(path, sr, (sig * 32767).astype("int16"))
        paths.append(path)
    return paths


def aci_task(path):
    """Compute one maad index on a file, as the planned engine would per task."""
    from maad import features, sound

    s, fs = sound.load(path)
    sxx, _tn, _fn, _ext = sound.spectrogram(s, fs, mode="amplitude")
    _, _, aci = features.acoustic_complexity_index(sxx)
    return {"pid": os.getpid(), "aci": float(aci)}


def kill_once_task(path, flag_path):
    """Kill the worker the first time it runs; succeed on the retry."""
    try:
        fd = os.open(flag_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.close(fd)
        _hard_kill(os.getpid())
        time.sleep(30)  # not reached
    except FileExistsError:
        pass
    return aci_task(path)


def poison_task(_path):
    """Kill the worker every time (a file that always triggers an OOM)."""
    _hard_kill(os.getpid())
    time.sleep(30)  # not reached


def _cluster():
    from distributed import LocalCluster

    return LocalCluster(
        n_workers=N_WORKERS,
        threads_per_worker=1,
        processes=True,
        dashboard_address=None,
    )


def run_checks(workdir):
    """Checks 1 to 5. Check 6 (parent killed) needs the outer harness."""
    import psutil
    from distributed import Client, as_completed
    from distributed.scheduler import KilledWorker

    report = {"frozen": bool(getattr(sys, "frozen", False)), "platform": sys.platform}
    paths = make_wavs(workdir)
    t0 = time.perf_counter()
    with _cluster() as cluster, Client(cluster) as client:
        report["cluster_start_s"] = round(time.perf_counter() - t0, 2)
        worker_pids = list(client.run(os.getpid).values())
        report["worker_pids"] = worker_pids

        # 1. All tasks complete in the frozen workers.
        futures = client.map(aci_task, paths, pure=False)
        results = [f.result(timeout=120) for f in as_completed(futures)]
        report["check1_all_tasks"] = len(results) == N_TASKS

        # 2. A worker killed once: the task is retried elsewhere.
        flag = os.path.join(workdir, "killed_once.flag")
        fut = client.submit(kill_once_task, paths[0], flag, pure=False)
        try:
            fut.result(timeout=120)
            report["check2_retry_after_kill"] = os.path.exists(flag)
        except Exception as exc:  # pylint: disable=broad-except
            report["check2_retry_after_kill"] = False
            report["check2_error"] = repr(exc)

        # 3. A poison task ends as KilledWorker, without hanging, and the
        #    cluster keeps working.
        fut = client.submit(poison_task, paths[1], pure=False)
        t1 = time.perf_counter()
        try:
            fut.result(timeout=180)
            report["check3_poison_isolated"] = False
        except KilledWorker:
            report["check3_poison_isolated"] = True
        except Exception as exc:  # pylint: disable=broad-except
            report["check3_poison_isolated"] = False
            report["check3_error"] = repr(exc)
        report["check3_seconds"] = round(time.perf_counter() - t1, 1)
        again = client.submit(aci_task, paths[2], pure=False).result(timeout=120)
        report["check3_cluster_still_works"] = bool(again)

        all_pids = set(worker_pids) | set(client.run(os.getpid).values())
        all_pids |= {p.pid for p in psutil.Process().children(recursive=True)}

    # 4. Clean close: no worker, nanny or helper process is left alive.
    time.sleep(3)
    alive, helpers = [], []
    for pid in all_pids:
        try:
            proc = psutil.Process(pid)
            if proc.status() == psutil.STATUS_ZOMBIE:
                continue
            cmdline = " ".join(proc.cmdline())
        except psutil.NoSuchProcess:
            continue
        # multiprocessing's resource tracker lives until this process exits; it
        # is not a worker and dies with us (check 6 covers the hard-kill case).
        (helpers if "resource_tracker" in cmdline else alive).append(cmdline[:160])
    report["check4_no_leftover_workers"] = not alive
    report["check4_alive"] = alive
    report["check4_resource_tracker_only"] = helpers

    # 5. The bundle did not start a second copy of the app (PAR-06): any child
    #    that runs this script's main would have written a marker.
    markers = [f for f in os.listdir(workdir) if f.startswith("main_started_")]
    report["check5_single_app_instance"] = len(markers) == 1
    report["check5_markers"] = len(markers)
    print(json.dumps(report), flush=True)


def run_orphan(workdir):
    """Start a cluster, record the worker PIDs, then die without cleaning up."""
    from distributed import Client

    cluster = _cluster()
    client = Client(cluster)
    import psutil

    pids = list(client.run(os.getpid).values())
    pids += [p.pid for p in psutil.Process().children(recursive=True)]
    with open(os.path.join(workdir, "pids.json"), "w", encoding="utf-8") as fh:
        json.dump(pids, fh)
    _hard_kill(os.getpid())


def main():
    """Entry point."""
    # A marker per process that reaches main(): more than one means the
    # workers re-ran the app instead of the multiprocessing bootstrap.
    # SPIKE_WORKDIR is set by run_checks.py and inherited by every child.
    marker_dir = os.environ["SPIKE_WORKDIR"]
    open(os.path.join(marker_dir, f"main_started_{os.getpid()}"), "w", encoding="utf-8").close()
    mode, workdir = sys.argv[1], sys.argv[2]
    if mode == "checks":
        run_checks(workdir)
    elif mode == "orphan":
        run_orphan(workdir)
    else:
        raise SystemExit(f"unknown mode {mode!r}")


if __name__ == "__main__":
    if os.environ.get("SPIKE_NO_FREEZE_SUPPORT") != "1":
        multiprocessing.freeze_support()
    main()
