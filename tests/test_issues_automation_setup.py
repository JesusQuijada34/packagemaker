from scripts.setup_issues_automation import PROMPT_PATH, build_payload


def test_payload_uses_remote_repo_and_issue_events():
    payload = build_payload("prompt")

    assert payload["trigger"]["type"] == "event"
    assert payload["trigger"]["source"] == "github"
    assert payload["trigger"]["on"] == ["issues.opened", "issue_comment.created"]
    assert payload["trigger"]["filter"] == (
        "repository.full_name == 'JesusQuijada34/packagemaker'"
    )
    assert payload["repos"] == [
        {"url": "https://github.com/JesusQuijada34/packagemaker", "ref": "main"}
    ]
    assert "plugin" not in payload
    assert "/tmp" not in str(payload)


def test_prompt_starts_with_ack_and_has_marker():
    text = PROMPT_PATH.read_text(encoding="utf-8")

    assert "<!-- openhands-reply -->" in text
    assert "primera acción" in text.lower()
    assert "OpenHands" in text
    assert "owner-proxy" in text
