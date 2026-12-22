"""The fixtures every test module takes"""
import pytest

from mobiflight import files


@pytest.fixture(autouse=True)
def unstamped(monkeypatch):
    # the command line's default stamp is the commit of mobiflight/version.py, which git archive fills in: none, as
    # in a git checkout, so the tests compare the same projects and cards in an archive too
    monkeypatch.setattr(files, "VERSION", None)


@pytest.fixture(autouse=True)
def plain(monkeypatch):
    # argparse colours "error:" from Python 3.15 on where FORCE_COLOR is set
    monkeypatch.setenv("PYTHON_COLORS", "0")
