# -*- coding: utf-8 -*-
"""Autoactualización por portal web (Q-041, descarga del commit).

El ZIP de GitHub se genera en memoria y se sirve con un ``opener`` de prueba:
se ejercita el código real de descarga, validación con ``safe_zip`` y aplicación
por diferencias, sin tocar la red.
"""

import io
import json
import urllib.error
import zipfile

import pytest

from lib import self_update, update_supervisor

SHA = "a1b2c3d4e5f60718293a4b5c6d7e8f9012345678"


def _archive(files, folder="JesusQuijada34-packagemaker-a1b2c3d"):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(f"{folder}/{name}" if folder else name, content)
    return buffer.getvalue()


def _opener(payload):
    calls = []

    def fetch(url, timeout):
        calls.append((url, timeout))
        return payload

    fetch.calls = calls
    return fetch


def _app_tree(root, version=1):
    (root / "lib").mkdir(parents=True)
    (root / "data").mkdir(parents=True)
    (root / "packagemaker.py").write_text(f"VERSION = {version}\n", encoding="utf-8")
    (root / "details.xml").write_text("<app/>\n", encoding="utf-8")
    (root / "lib" / "core.py").write_text(f"VERSION = {version}\n", encoding="utf-8")
    (root / "data" / "user.json").write_text('{"keep": true}', encoding="utf-8")


def test_download_extracts_and_unwraps_the_github_folder(tmp_path):
    payload = _archive(
        {
            "packagemaker.py": "VERSION = 2\n",
            "details.xml": "<app/>\n",
            "lib/core.py": "VERSION = 2\n",
        }
    )

    result = self_update.download_commit_archive(SHA, tmp_path / "stage", opener=_opener(payload))

    assert result.ok is True
    assert result.reason == self_update.REASON_OK
    tree = tmp_path / "stage" / "raw" / "JesusQuijada34-packagemaker-a1b2c3d"
    assert result.path == str(tree)
    assert (tree / "packagemaker.py").read_text(encoding="utf-8") == "VERSION = 2\n"
    assert result.size == len(payload)


def test_download_builds_the_repository_url_from_the_sha(tmp_path):
    payload = _archive({"packagemaker.py": "", "details.xml": "", "lib/core.py": ""})
    fetch = _opener(payload)

    self_update.download_commit_archive(SHA, tmp_path / "stage", opener=fetch)

    assert fetch.calls and fetch.calls[0][0] == self_update.ARCHIVE_URL.format(sha=SHA)
    assert "a1b2c3d4e5f60718293a4b5c6d7e8f9012345678" in fetch.calls[0][0]


def test_download_rejects_an_invalid_sha_without_calling_the_network(tmp_path):
    fetch = _opener(b"never used")

    result = self_update.download_commit_archive(
        "https://evil.example/archive.zip", tmp_path / "stage", opener=fetch
    )

    assert result.ok is False
    assert result.reason == self_update.REASON_BAD_SHA
    assert fetch.calls == []


def test_download_rejects_path_traversal(tmp_path):
    payload = _archive({"packagemaker.py": "", "details.xml": "", "lib/core.py": "", "../evil.txt": "x"})

    result = self_update.download_commit_archive(SHA, tmp_path / "stage", opener=_opener(payload))

    assert result.ok is False
    assert result.reason == self_update.REASON_BAD_ARCHIVE
    assert not (tmp_path / "evil.txt").exists()


def test_download_rejects_an_incomplete_archive(tmp_path):
    payload = _archive({"packagemaker.py": "", "details.xml": ""})

    result = self_update.download_commit_archive(SHA, tmp_path / "stage", opener=_opener(payload))

    assert result.ok is False
    assert result.reason == self_update.REASON_INCOMPLETE


def test_download_rejects_an_archive_from_another_commit(tmp_path):
    payload = _archive(
        {"packagemaker.py": "", "details.xml": "", "lib/core.py": ""},
        folder="JesusQuijada34-packagemaker-ffffffff",
    )

    result = self_update.download_commit_archive(SHA, tmp_path / "stage", opener=_opener(payload))

    assert result.ok is False
    assert result.reason == self_update.REASON_MISMATCH


def test_download_rejects_an_oversized_payload(tmp_path):
    payload = _archive({"packagemaker.py": "", "details.xml": "", "lib/core.py": ""})

    result = self_update.download_commit_archive(
        SHA, tmp_path / "stage", opener=_opener(payload), max_bytes=16
    )

    assert result.ok is False
    assert result.reason == self_update.REASON_TOO_LARGE


def test_download_reports_http_failures(tmp_path):
    def failing(url, timeout):
        raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

    result = self_update.download_commit_archive(SHA, tmp_path / "stage", opener=failing)

    assert result.ok is False
    assert result.reason == self_update.REASON_DOWNLOAD
    assert "404" in result.detail


def test_apply_from_web_updates_the_tree_and_preserves_user_data(tmp_path):
    _app_tree(tmp_path)
    payload = _archive(
        {
            "packagemaker.py": "VERSION = 2\n",
            "details.xml": "<app/>\n",
            "lib/core.py": "VERSION = 2\n",
            "lib/extra.py": "NEW = True\n",
        }
    )

    result = self_update.apply_from_web(SHA, tmp_path, opener=_opener(payload))

    assert result.ok is True
    assert result.current == SHA
    assert (tmp_path / "packagemaker.py").read_text(encoding="utf-8") == "VERSION = 2\n"
    assert (tmp_path / "lib" / "extra.py").is_file()
    assert (tmp_path / "data" / "user.json").read_text(encoding="utf-8") == '{"keep": true}'
    report = json.loads((tmp_path / "data" / update_supervisor.REPORT_FILE).read_text(encoding="utf-8"))
    assert report["current"] == SHA
    assert report["source"] == "web"
    assert len(report["archive_sha256"]) == 64
    assert any(item["path"] == "packagemaker.py" for item in report["changes"])
    assert not self_update.staging_dir(tmp_path, SHA).exists()


def test_apply_from_web_leaves_the_tree_untouched_when_the_archive_is_bad(tmp_path):
    _app_tree(tmp_path)
    payload = _archive({"packagemaker.py": "", "details.xml": "", "lib/core.py": "", "../evil.txt": "x"})

    result = self_update.apply_from_web(SHA, tmp_path, opener=_opener(payload))

    assert result.ok is False
    assert result.detail == self_update.REASON_BAD_ARCHIVE
    assert (tmp_path / "packagemaker.py").read_text(encoding="utf-8") == "VERSION = 1\n"


def test_apply_from_web_is_skipped_in_metered_mode(tmp_path):
    _app_tree(tmp_path)
    fetch = _opener(b"never used")

    result = self_update.apply_from_web(
        SHA, tmp_path, network_mode="metered", opener=fetch
    )

    assert result.ok is False
    assert result.detail == self_update.REASON_METERED
    assert fetch.calls == []


def test_apply_from_web_can_be_disabled_by_env(tmp_path, monkeypatch):
    _app_tree(tmp_path)
    monkeypatch.setenv(self_update.DISABLE_ENV, "0")
    fetch = _opener(b"never used")

    result = self_update.apply_from_web(SHA, tmp_path, opener=fetch)

    assert result.ok is False
    assert result.detail == self_update.REASON_DISABLED
    assert fetch.calls == []


def test_web_plan_allows_a_copy_without_git(tmp_path):
    plan = self_update.web_plan(tmp_path, network_mode="unrestricted")

    assert plan.can_apply is True
    assert plan.reason == self_update.REASON_OK


def test_web_plan_honours_the_metered_switch(tmp_path):
    plan = self_update.web_plan(tmp_path, network_mode="metered")

    assert plan.can_apply is False
    assert plan.reason == self_update.REASON_METERED


def test_web_plan_refuses_a_frozen_install(tmp_path, monkeypatch):
    monkeypatch.setattr(self_update, "is_frozen", lambda: True)

    plan = self_update.web_plan(tmp_path, network_mode="unrestricted")

    assert plan.can_apply is False
    assert plan.reason == self_update.REASON_FROZEN


def test_result_reports_a_change_from_the_web_without_a_local_commit():
    result = self_update.Result(True, current="d" * 40, changes=(object(),))

    assert result.changed is True


@pytest.mark.parametrize("value", ["", "zzzz", "../x", "a1b2c3"])
def test_web_plan_rejects_odd_shas_only_when_downloading(tmp_path, value):
    result = self_update.download_commit_archive(value, tmp_path / "stage", opener=_opener(b""))

    assert result.ok is False
    assert result.reason == self_update.REASON_BAD_SHA
