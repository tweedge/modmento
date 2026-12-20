# modmento

[![License](https://img.shields.io/github/license/tweedge/modmento)](https://github.com/tweedge/modmento) [![Lint](https://github.com/tweedge/modmento/actions/workflows/lint.yml/badge.svg)](https://github.com/tweedge/modmento/actions/workflows/lint.yml) [![CI](https://github.com/tweedge/modmento/actions/workflows/publish.yml/badge.svg)](https://github.com/tweedge/modmento/actions/workflows/publish.yml) [![hey i'm tweedge](https://chris.partridge.tech/images/badges/blog.svg)](https://chris.partridge.tech) [![i do nerd stuff](https://chris.partridge.tech/images/badges/mastodon.svg)](https://cybersecurity.theater/@tweedge) [![come say hi](https://chris.partridge.tech/images/badges/bluesky.svg)](https://bsky.app/profile/tweedge.net)

Archives Reddit posts, comments, and moderator actions to an S3 bucket, in real time, for the subreddits you configure.

## Why

Pushshift and Arctic Shift are excellent general-purpose Reddit archives, but they are not built around a moderator's needs. modmento is a small, self-hosted stream that captures the events moderators care about as they happen:

- **New posts and comments** as they are created.
- **Edits** to posts and comments.
- **Reports**, **spam actions**, and **removals** from the mod queue.
- The **mod log** (bans, approvals, removals, etc.).

It archives to storage *you* control, so you keep a durable record of moderation history even when content is later deleted or a third-party archive is unavailable or rate-limited. This is useful for appeals, transparency reports, and reconstructing what a user posted or what a mod did at a given time.

## How it works

`src/daemon.py` starts one worker thread per stream per subreddit. Each worker uses [PRAW](https://praw.readthedocs.io/) to read a Reddit stream and writes each item to S3 as a single zlib-compressed JSON object. Object keys look like:

```
{subreddit}/comment/{id}/{epoch}.zz
{subreddit}/comment/{id}/{epoch}-edited.zz
{subreddit}/submission/{id}/{epoch}-reported.zz
{subreddit}/modlog/{epoch}-{action_id}.zz
```

Each object is `zlib.compress(json.dumps(data), level=9)`. Decompress with zlib and parse as JSON.

A small supervisor loop checks every 5 minutes that all workers are alive and current, and pings an optional heartbeat URL (e.g. a dead-man's-switch) when everything looks healthy.

## Configuration

Set these environment variables (see `src/config.py`):

| Variable | Purpose |
| --- | --- |
| `PRAW_CLIENT_ID` | Reddit app client ID |
| `PRAW_CLIENT_SECRET` | Reddit app client secret |
| `PRAW_REFRESH_TOKEN` | Reddit OAuth refresh token (see `obtain_refresh_token.py`) |
| `S3_BUCKET` | Target bucket name |
| `S3_REGION` | S3 region |
| `S3_ENDPOINT_URL` | S3 endpoint (for S3-compatible providers) |
| `S3_ACCESS_KEY_ID` | S3 access key |
| `S3_SECRET_KEY` | S3 secret key |
| `HEARTBEAT_URL` | Optional URL to GET after a healthy cycle |

`obtain_refresh_token.py` is a one-time helper that walks through Reddit's OAuth flow and prints a refresh token.

## Running

Locally:

```sh
pip install -r requirements.txt
python3 src/daemon.py                                  # default subreddits
python3 src/daemon.py -s cybersecurity -s cybersecurity_help
python3 src/daemon.py -v                               # per-cycle health lines
python3 src/daemon.py -d                               # debug
```

Pass `-s/--subreddit` once per subreddit to monitor (repeatable). If omitted, it defaults to `cybersecurity` and `cybersecurity_help`.

Docker (published to GHCR):

```sh
docker run -d --restart unless-stopped \
  -e PRAW_CLIENT_ID=... -e PRAW_CLIENT_SECRET=... -e PRAW_REFRESH_TOKEN=... \
  -e S3_BUCKET=... -e S3_REGION=... -e S3_ENDPOINT_URL=... \
  -e S3_ACCESS_KEY_ID=... -e S3_SECRET_KEY=... \
  ghcr.io/tweedge/modmento:latest \
  -s cybersecurity -s cybersecurity_help
```

Pushes to `main` build and publish the image via `.github/workflows/publish.yml`.

## Development

```sh
pip install -r requirements-dev.txt
ruff check src/ tests/          # lint
ruff format --check src/ tests/ # formatting
mypy src/                       # type check
pytest -q                       # tests
```

CI runs these on every pull request and on pushes to `main` (`.github/workflows/lint.yml`). The pinned `boto3==1.18.11` requires Python 3.11, which matches the image.

## License

MIT. See `LICENSE`.
