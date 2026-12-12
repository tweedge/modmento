"""Tests for S3 key layout and CLI parsing. Key layout is correctness-critical
(a wrong key silently scatters the archive), and it is pure apart from the epoch
timestamp, which we match structurally rather than by exact value."""

import re
from types import SimpleNamespace

import daemon


def test_item_key_comment_layout():
    item = SimpleNamespace(id="abc123")
    key = daemon._item_key("comment", "")("cybersecurity", item)
    assert re.fullmatch(r"cybersecurity/comment/abc123/\d+\.zz", key)


def test_item_key_appends_suffix():
    item = SimpleNamespace(id="abc123")
    key = daemon._item_key("comment", "edited")("cybersecurity", item)
    assert re.fullmatch(r"cybersecurity/comment/abc123/\d+-edited\.zz", key)


def test_item_key_submission_reported():
    item = SimpleNamespace(id="xyz")
    key = daemon._item_key("submission", "reported")("cybersecurity_help", item)
    assert re.fullmatch(r"cybersecurity_help/submission/xyz/\d+-reported\.zz", key)


def test_modlog_key_uses_created_utc_and_id():
    item = SimpleNamespace(id="ModAction_deadbeef", created_utc=1700000000.0)
    key = daemon._modlog_key("cybersecurity", item)
    assert key == "cybersecurity/modlog/1700000000-ModAction_deadbeef.zz"


def test_build_daemons_one_subreddit_yields_nine():
    daemons = daemon.build_daemons(["rust"])
    assert len(daemons) == 9
    assert {d.subreddit for d in daemons} == {"rust"}


def test_build_daemons_two_subreddits_yields_eighteen():
    daemons = daemon.build_daemons(["a", "b"])
    assert len(daemons) == 18
    assert {d.subreddit for d in daemons} == {"a", "b"}


def test_modlog_requires_created_utc():
    daemons = daemon.build_daemons(["rust"])
    modlog = next(d for d in daemons if d.name == "StreamModlog")
    assert modlog.required == ("id", "created_utc")


def test_parse_args_defaults_to_no_subreddits():
    args = daemon.parse_args([])
    assert args.subreddits is None


def test_parse_args_repeatable_subreddit_flag():
    args = daemon.parse_args(["-s", "a", "-s", "b"])
    assert args.subreddits == ["a", "b"]


def test_parse_args_long_subreddit_flag():
    args = daemon.parse_args(["--subreddit", "x"])
    assert args.subreddits == ["x"]


def test_parse_args_verbosity_flags():
    assert daemon.parse_args(["-v"]).verbose is True
    assert daemon.parse_args(["-d"]).debug is True
    assert daemon.parse_args([]).verbose is False
