import os
import uuid
from pathlib import Path
import pytest


def pytest_configure(config):
    # Windows sandbox principals may leave the shared OS pytest temp root unreadable.
    # Each run gets a new workspace-local path; no existing user directory is removed.
    if os.name=='nt' and config.option.basetemp is None:
        root=Path(__file__).resolve().parents[2]/'.runtime'
        root.mkdir(exist_ok=True)
        candidate=(root/('pytest-'+uuid.uuid4().hex)).resolve()
        if not candidate.is_relative_to(root.resolve()): raise RuntimeError('Unsafe temp path')
        config.option.basetemp=str(candidate)


@pytest.fixture(autouse=True)
def no_private_models_in_unit_tests(monkeypatch):
    # Unit/regression tests remain reproducible without private training artifacts.
    monkeypatch.setenv('YOLO_ENABLED','false')
    monkeypatch.setenv('YOLO_WEIGHTS_PATH','')
    monkeypatch.setenv('AUDIO_MODE','disabled')
    monkeypatch.setenv('PADDLE_OCR_ENABLED','false')
    monkeypatch.delenv('E5_MODEL_PATH',raising=False)
    from app import main,pipeline,workflow_service
    for module in (main,pipeline,workflow_service):monkeypatch.setattr(module,'MODE','local')
