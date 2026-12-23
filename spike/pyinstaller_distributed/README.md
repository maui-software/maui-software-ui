# Spike: PyInstaller bundle with `dask.distributed` (EXE-07)

Throwaway prototype for task R.1 of the maui-software development plan (`review/12-plano.md`). It answers one question: can the desktop bundle run the executor planned for maui 0.3 (`dask.distributed`, `LocalCluster` with process workers)? If not, the plan falls back to a loky backend for the bundle only (task F2.5c).

This branch is not meant to be merged. The results go to `review/13-prototipo-pyinstaller.md` in maui-software.

## Checks

`run_checks.py` runs `spike_app.py`, either as a plain script or as a bundle, and reports:

1. all tasks complete in the workers;
2. a worker killed once (as the OOM killer would): the task is retried;
3. a task that always kills its worker ends as `KilledWorker` without hanging, and the cluster keeps working;
4. after a clean close no worker or nanny process is left (the multiprocessing resource tracker is listed apart: it exits with the app);
5. no worker re-runs the app's `main` (PAR-06);
6. when the app is killed hard, its workers die too.

## Run

```bash
pip install "distributed>=2026.1" scikit-maad soundfile psutil pyinstaller
python run_checks.py python spike_app.py
pyinstaller -y --onedir --name spike_app spike_app.py && python run_checks.py dist/spike_app/spike_app
pyinstaller -y --onefile --name spike_app_onefile spike_app.py && python run_checks.py dist/spike_app_onefile
SPIKE_NO_FREEZE_SUPPORT=1 python run_checks.py dist/spike_app/spike_app   # expected to fail
```

The workflow `.github/workflows/spike-pyinstaller.yml` runs the same on Linux, Windows and macOS.
