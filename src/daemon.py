import argparse
import logging
import os
import time

import requests

from config import heartbeat_url
from utilities import DaemonBuilder


class Stream(DaemonBuilder):
    def __init__(self, name, subreddit, tolerance, stream, key, required=("id",)):
        super().__init__()
        self.name = name
        self.subreddit = subreddit
        self.tolerance = tolerance
        self.stream = stream
        self.key = key
        self.required = required

    def implement_run(self):
        for item in self.stream(self.reddit.subreddit(self.subreddit)):
            self.is_item_ok(item, self.required)
            self.save(self.key(self.subreddit, item), item)
            self.confirm(item)


def _item_key(kind, suffix):
    def build(subreddit, item):
        tail = f"-{suffix}" if suffix else ""
        return f"{subreddit}/{kind}/{item.id}/{round(time.time())}{tail}.zz"

    return build


def _modlog_key(subreddit, item):
    return f"{subreddit}/modlog/{round(item.created_utc)}-{item.id}.zz"


def build_daemons(subreddits):
    daemons = []
    for sub in subreddits:
        daemons += [
            Stream(
                "StreamComments",
                sub,
                60 * 60 * 8,
                lambda s: s.stream.comments(),
                _item_key("comment", ""),
            ),
            Stream(
                "StreamEditedComments",
                sub,
                60 * 60 * 72,
                lambda s: s.mod.stream.edited("comments"),
                _item_key("comment", "edited"),
            ),
            Stream(
                "StreamReportedComments",
                sub,
                60 * 60 * 72,
                lambda s: s.mod.stream.reports("comments"),
                _item_key("comment", "reported"),
            ),
            Stream(
                "StreamSpammedComments",
                sub,
                60 * 60 * 72,
                lambda s: s.mod.stream.spam("comments"),
                _item_key("comment", "spam"),
            ),
            Stream(
                "StreamSubmissions",
                sub,
                60 * 60 * 8,
                lambda s: s.stream.submissions(),
                _item_key("submission", ""),
            ),
            Stream(
                "StreamEditedSubmissions",
                sub,
                60 * 60 * 72,
                lambda s: s.mod.stream.edited("submissions"),
                _item_key("submission", "edited"),
            ),
            Stream(
                "StreamReportedSubmissions",
                sub,
                60 * 60 * 72,
                lambda s: s.mod.stream.reports("submissions"),
                _item_key("submission", "reported"),
            ),
            Stream(
                "StreamSpammedSubmissions",
                sub,
                60 * 60 * 72,
                lambda s: s.mod.stream.spam("submissions"),
                _item_key("submission", "spam"),
            ),
            Stream(
                "StreamModlog",
                sub,
                60 * 60 * 12,
                lambda s: s.mod.stream.log(),
                _modlog_key,
                required=("id", "created_utc"),
            ),
        ]
    return daemons


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description=("Streams moderation data from Reddit to S3 for archival")
    )
    parser.add_argument(
        "-d", "--debug", help="Output a metric shitton of runtime data", action="store_true"
    )
    parser.add_argument(
        "-v",
        "--verbose",
        help="Output a reasonable amount of runtime data",
        action="store_true",
    )
    parser.add_argument(
        "-s",
        "--subreddit",
        dest="subreddits",
        metavar="SUB",
        action="append",
        help="Subreddit to monitor (repeatable). Defaults to cybersecurity and cybersecurity_help.",
    )
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)

    if args.debug:
        log_level = logging.DEBUG
    elif args.verbose:
        log_level = logging.INFO
    else:
        log_level = logging.WARNING

    logging.basicConfig(format="%(levelname)-8s %(message)s", level=log_level)

    subreddits = args.subreddits or ["cybersecurity", "cybersecurity_help"]
    primary_subreddit = subreddits[0]
    daemons = build_daemons(subreddits)

    for daemon in daemons:
        print(f"Starting {daemon.name} thread")
        daemon.start()

    while True:
        time.sleep(300)
        report_healthy = True
        for daemon in daemons:
            if not daemon.is_alive():
                os._exit(1)

            headroom = round((daemon.last_epoch + daemon.tolerance - time.time()) / (60 * 60), 2)
            if daemon.last_epoch + daemon.tolerance < time.time():
                print(f"{daemon.name} on {daemon.subreddit} may be out of date ({headroom!s}h)")
                if daemon.subreddit == primary_subreddit and "Reported" not in daemon.name:
                    report_healthy = False
            else:
                print(
                    f"{daemon.name} on {daemon.subreddit} appears to be up-to-date ({headroom!s}h)"
                )

        if report_healthy and heartbeat_url:
            print("Sending heartbeat because all daemons appear to be up-to-date")
            try:
                requests.get(heartbeat_url, timeout=5)
            except Exception as e:
                print(f"Heartbeat was not successful, got error {e}")


if __name__ == "__main__":
    main()
