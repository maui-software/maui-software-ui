"""The app and every page import against the installed maui-software.

A page that calls a maui function that no longer exists fails at import
time, and then the whole Dash app fails to start (UI-01). These tests catch
that before a release of the library or of the app.
"""

import importlib
import os
import wave
from pathlib import Path

import numpy as np
import pytest
from maui import eda, visualizations

ROOT = Path(__file__).resolve().parent.parent
PAGES = sorted(path.stem for path in (ROOT / "pages").glob("*.py") if path.stem != "__init__")


@pytest.fixture(scope="module")
def dash_app():
    """The Dash app, imported from the repository root as app.py expects."""
    cwd = os.getcwd()
    os.chdir(ROOT)
    try:
        app_module = importlib.import_module("app")
    finally:
        os.chdir(cwd)
    return app_module


def test_every_page_is_registered(dash_app):  # pylint: disable=unused-argument,redefined-outer-name
    """Importing the app registers one Dash page per file in pages/."""
    import dash  # pylint: disable=import-outside-toplevel

    registered = sorted(page["module"].split(".")[-1] for page in dash.page_registry.values())
    assert registered == PAGES


def _find_component(component, component_id):
    """Find a component by id in a Dash layout tree."""
    if getattr(component, "id", None) == component_id:
        return component
    children = getattr(component, "children", None)
    if children is None or isinstance(children, str):
        return None
    if not isinstance(children, (list, tuple)):
        children = [children]
    for child in children:
        found = _find_component(child, component_id)
        if found is not None:
            return found
    return None


def test_eda_page_uses_stacked_bar_analysis(dash_app):  # pylint: disable=unused-argument,redefined-outer-name
    """The eda page calls the new name, not the alias removed in maui 0.3."""
    page = importlib.import_module("pages.eda")

    functions = [config["func"] for config in page.VISUALIZACOES.values()]
    assert eda.stacked_bar_analysis in functions
    assert all(func.__name__ != "histogram_analysis" for func in functions)


def _sine_wav(path):
    """Write a 1 s, 8 kHz mono sine wave."""
    rate = 8000
    samples = (0.5 * np.sin(2 * np.pi * 440 * np.arange(rate) / rate) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(samples.tobytes())
    return path


def test_spectrogram_modes_work_in_maui(dash_app, tmp_path):  # pylint: disable=unused-argument,redefined-outer-name
    """Every mode the spectrogram page offers draws a spectrogram."""
    page = importlib.import_module("pages.spectrograms")
    select = _find_component(page.layout, "spectrogram-mode")
    modes = [option["value"] for option in select.data]
    wav = _sine_wav(tmp_path / "sine.wav")

    assert modes == ["psd", "amplitude", "complex"]
    for mode in modes:
        fig = visualizations.spectrogram_plot(str(wav), mode=mode, show_plot=False)
        assert np.isfinite(np.asarray(fig.data[0].z, dtype=float)).all()
