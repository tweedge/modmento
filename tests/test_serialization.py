"""Tests for the pure, correctness-critical logic: archive serialization and
S3 key layout. These are deliberately narrow: they cover the parts where a bug
would silently corrupt archived data, and nothing that needs network, threads,
or a real clock."""

import zlib
from json import loads
from types import SimpleNamespace

from utilities import DaemonBuilder


class Dummy(DaemonBuilder):
    def implement_run(self):
        pass


def make_item(**fields):
    """Build a PRAW-like object: praw_to_dict reads item.__dict__."""
    return SimpleNamespace(**fields)


def test_praw_to_dict_strips_private_fields():
    item = make_item(id="abc", body="hi", _fetched=True, _reddit=object())
    assert Dummy().praw_to_dict(item) == {"id": "abc", "body": "hi"}


def test_praw_to_dict_converts_author_object_to_name():
    item = make_item(id="abc", author=SimpleNamespace(name="spez"))
    assert Dummy().praw_to_dict(item)["author"] == "spez"


def test_praw_to_dict_keeps_string_author():
    item = make_item(id="abc", author="[deleted]")
    assert Dummy().praw_to_dict(item)["author"] == "[deleted]"


def test_praw_to_dict_author_without_name_falls_back_to_deleted():
    item = make_item(id="abc", author=SimpleNamespace())
    assert Dummy().praw_to_dict(item)["author"] == "[deleted]"


def test_praw_to_dict_converts_subreddit_object_to_display_name():
    item = make_item(id="abc", subreddit=SimpleNamespace(display_name="cybersecurity"))
    assert Dummy().praw_to_dict(item)["subreddit"] == "cybersecurity"


def test_praw_to_dict_flattens_poll_data_with_vote_counts():
    options = [
        SimpleNamespace(text="yes", vote_count=10),
        SimpleNamespace(text="no", vote_count=3),
    ]
    item = make_item(id="abc", poll_data=SimpleNamespace(options=options))
    assert Dummy().praw_to_dict(item)["poll_data"] == {"yes": 10, "no": 3}


def test_praw_to_dict_poll_option_without_vote_count_defaults_to_zero():
    options = [SimpleNamespace(text="abstain")]
    item = make_item(id="abc", poll_data=SimpleNamespace(options=options))
    assert Dummy().praw_to_dict(item)["poll_data"] == {"abstain": 0}


def test_praw_to_dict_leaves_unrelated_fields_untouched():
    item = make_item(id="abc", score=42, permalink="/r/x/comments/abc/")
    out = Dummy().praw_to_dict(item)
    assert out["score"] == 42
    assert out["permalink"] == "/r/x/comments/abc/"


def test_save_compresses_as_zlib_json_roundtrips():
    saved = {}

    class FakeClient:
        def put_object(self, Bucket, Key, Body):
            saved["bucket"] = Bucket
            saved["key"] = Key
            saved["body"] = Body

    d = Dummy()
    d.client = FakeClient()
    d.save("cybersecurity/comment/abc/123.zz", make_item(id="abc", body="hello"))

    assert saved["key"] == "cybersecurity/comment/abc/123.zz"
    assert zlib.decompress(saved["body"]) == b'{"id": "abc", "body": "hello"}'
    assert loads(zlib.decompress(saved["body"])) == {"id": "abc", "body": "hello"}
