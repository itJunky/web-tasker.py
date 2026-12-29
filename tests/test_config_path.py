# -*- coding: utf-8 -*-
import importlib
import os
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)


def _write_test_config(directory, filename="test_config.py"):
    db_file = os.path.join(directory, "test_app.db").replace("\\", "/")
    cfg_path = os.path.join(directory, filename)
    with open(cfg_path, "w", encoding="utf-8") as fh:
        fh.write(
            "SQLALCHEMY_TRACK_MODIFICATIONS = False\n"
            "SECRET_KEY = 'test-secret'\n"
            "TESTING = True\n"
            f"SQLALCHEMY_DATABASE_URI = 'sqlite:///{db_file}'\n"
        )
    return cfg_path


def _import_web_tasker_with_temp_config(tmp_path, monkeypatch):
    _write_test_config(str(tmp_path), "test_config.py")
    monkeypatch.setenv("WEB_TASKER_INSTANCE_PATH", str(tmp_path))
    monkeypatch.setenv("WEB_TASKER_CONFIG", "test_config.py")
    sys.modules.pop("web_tasker.views", None)
    sys.modules.pop("web_tasker", None)
    return importlib.import_module("web_tasker")


def test_resolve_instance_path_defaults_to_project_root(tmp_path, monkeypatch):
    wt = _import_web_tasker_with_temp_config(tmp_path, monkeypatch)
    monkeypatch.delenv("WEB_TASKER_INSTANCE_PATH", raising=False)

    resolved = wt.resolve_instance_path("config_db.py")
    assert resolved == wt.PROJECT_ROOT
    assert os.path.isfile(os.path.join(resolved, "config_db.py"))


def test_resolve_instance_path_env_and_explicit_override(tmp_path, monkeypatch):
    wt = _import_web_tasker_with_temp_config(tmp_path, monkeypatch)

    env_dir = tmp_path / "env_cfg"
    env_dir.mkdir()
    explicit_dir = tmp_path / "explicit_cfg"
    explicit_dir.mkdir()

    monkeypatch.setenv("WEB_TASKER_INSTANCE_PATH", str(env_dir))
    assert wt.resolve_instance_path("config_db.py") == os.path.abspath(str(env_dir))
    assert wt.resolve_instance_path(
        "config_db.py", instance_path=str(explicit_dir)
    ) == os.path.abspath(str(explicit_dir))


def test_resolve_instance_path_docker_fallback(tmp_path, monkeypatch):
    wt = _import_web_tasker_with_temp_config(tmp_path, monkeypatch)
    monkeypatch.delenv("WEB_TASKER_INSTANCE_PATH", raising=False)

    fake_project_root = tmp_path / "empty_root"
    fake_project_root.mkdir()
    fake_docker_dir = tmp_path / "docker_code"
    fake_docker_dir.mkdir()
    _write_test_config(str(fake_docker_dir), "config_db.py")

    monkeypatch.setattr(wt, "PROJECT_ROOT", str(fake_project_root))
    monkeypatch.setattr(wt, "DEFAULT_DOCKER_INSTANCE_PATH", str(fake_docker_dir))

    assert wt.resolve_instance_path("config_db.py") == os.path.abspath(str(fake_docker_dir))


def test_create_app_and_index_route(tmp_path, monkeypatch):
    wt = _import_web_tasker_with_temp_config(tmp_path, monkeypatch)
    assert os.path.abspath(wt.app.instance_path) == os.path.abspath(str(tmp_path))

    client = wt.app.test_client()
    response = client.get("/")
    assert response.status_code == 200
