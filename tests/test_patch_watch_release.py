# -*- coding: utf-8 -*-
"""Issue #59: canal de releases para instalaciones sin clon de git."""

import json
import os
import urllib.error

import pytest

from lib import patch_watch


class _Response:
    def __init__(self, payload):
        self._payload = payload

    def read(self):
        return json.dumps(self._payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _opener(payload=None, error=None):
    calls = []

    def opener(url, timeout=8.0):
        calls.append({"url": url, "timeout": timeout})
        if error is not None:
            raise error
        return _Response(payload)

    opener.calls = calls
    return opener


def _release(tag="v3.3.0", name="Package Maker 3.3.0"):
    return {
        "tag_name": tag,
        "name": name,
        "html_url": "https://github.com/JesusQuijada34/packagemaker/releases/tag/" + tag,
        "published_at": "2026-12-01T10:00:00Z",
    }


def _commit(sha="a" * 40):
    return {
        "sha": sha,
        "commit": {"message": "fix: algo", "author": {"date": "2026-11-27T20:00:00Z"}},
    }


@pytest.fixture(autouse=True)
def _without_env_disable():
    previous = os.environ.pop(patch_watch.DISABLE_ENV, None)
    yield
    if previous is not None:
        os.environ[patch_watch.DISABLE_ENV] = previous


class TestChannelDetection:
    def test_a_git_checkout_uses_the_commit_channel(self, tmp_path):
        (tmp_path / ".git").mkdir()
        assert patch_watch.is_git_checkout(tmp_path)

    def test_a_plain_folder_uses_the_release_channel(self, tmp_path):
        assert not patch_watch.is_git_checkout(tmp_path)


class TestVersions:
    def test_versions_are_compared_numerically(self):
        assert patch_watch.version_is_newer("v3.3.0", "3.2.7")
        assert not patch_watch.version_is_newer("v3.2.7", "3.2.7")
        assert patch_watch.version_is_newer("3.2.7-26.06", "3.2.7-26.05")

    def test_parse_version_ignores_prefixes_and_punctuation(self):
        assert patch_watch.parse_version("v3.2.7-26.05-20.13") == (
            3,
            2,
            7,
            26,
            5,
            20,
            13,
        )


class TestReleasePayload:
    def test_fetch_reads_the_release_endpoint(self):
        opener = _opener(_release())
        release = patch_watch.fetch_latest_release(opener=opener, timeout=3.0)
        assert release.tag == "v3.3.0"
        assert release.name == "Package Maker 3.3.0"
        assert release.url.endswith("/v3.3.0")
        assert opener.calls[0]["url"] == patch_watch.RELEASES_API_URL

    def test_an_invalid_payload_is_rejected(self):
        with pytest.raises(patch_watch.PatchWatchError):
            patch_watch.parse_release_payload({})


class TestReleaseCheck:
    def _check(self, tmp_path, opener, local_version, **kwargs):
        return patch_watch.check_for_update(
            tmp_path,
            opener=opener,
            local_version=local_version,
            path=tmp_path / "state.json",
            now=1000.0,
            **kwargs,
        )

    def test_a_newer_release_is_reported_with_its_url(self, tmp_path):
        status = self._check(tmp_path, _opener(_release()), "3.2.7")
        assert status.kind == patch_watch.STATUS_AVAILABLE
        assert status.channel == patch_watch.CHANNEL_RELEASE
        assert status.release_version == "v3.3.0"
        assert status.release_url.endswith("/v3.3.0")

    def test_the_same_release_is_up_to_date(self, tmp_path):
        status = self._check(tmp_path, _opener(_release("v3.2.7")), "3.2.7")
        assert status.kind == patch_watch.STATUS_UP_TO_DATE
        assert status.channel == patch_watch.CHANNEL_RELEASE

    def test_an_older_release_is_not_offered(self, tmp_path):
        status = self._check(tmp_path, _opener(_release("v3.0.0")), "3.2.7")
        assert status.kind == patch_watch.STATUS_UP_TO_DATE

    def test_an_unknown_local_version_is_not_reported_as_available(self, tmp_path):
        status = self._check(tmp_path, _opener(_release()), "0.0.0")
        assert status.kind == patch_watch.STATUS_UNKNOWN

    def test_an_offline_release_check_does_not_crash(self, tmp_path):
        opener = _opener(error=urllib.error.URLError("sin red"))
        status = self._check(tmp_path, opener, "3.2.7")
        assert status.kind == patch_watch.STATUS_OFFLINE
        assert status.channel == patch_watch.CHANNEL_RELEASE

    def test_metered_mode_does_not_call_the_network(self, tmp_path):
        opener = _opener(_release())
        status = self._check(tmp_path, opener, "3.2.7", network_mode="metered")
        assert status.kind == patch_watch.STATUS_METERED
        assert opener.calls == []


class TestGitChannel:
    def test_a_clone_still_compares_commits(self, tmp_path):
        (tmp_path / ".git").mkdir()
        (tmp_path / ".git" / "HEAD").write_text("ref: refs/heads/main\n")
        refs = tmp_path / ".git" / "refs" / "heads"
        refs.mkdir(parents=True)
        (refs / "main").write_text("b" * 40 + "\n")
        opener = _opener(_commit("a" * 40))
        status = patch_watch.check_for_update(
            tmp_path, opener=opener, path=tmp_path / "state.json", now=1000.0
        )
        assert status.kind == patch_watch.STATUS_AVAILABLE
        assert status.channel == patch_watch.CHANNEL_GIT
        assert opener.calls[0]["url"] == patch_watch.API_URL

    def test_check_for_patch_keeps_the_commit_channel(self, tmp_path):
        opener = _opener(_commit("a" * 40))
        status = patch_watch.check_for_patch(
            tmp_path, opener=opener, path=tmp_path / "state.json", now=1000.0
        )
        assert status.channel == patch_watch.CHANNEL_GIT
        assert opener.calls[0]["url"] == patch_watch.API_URL
