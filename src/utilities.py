import boto3, logging, praw, random, time, threading, zlib
from abc import abstractmethod
from config import *
from json import dumps, JSONEncoder


class DaemonBuilder(threading.Thread):
    def __init__(self):
        threading.Thread.__init__(self)
        self.logger = logging.getLogger()
        self.name = self.__class__.__name__
        self.last_epoch = 0

    def confirm(self, item):
        if item.created_utc > self.last_epoch:
            self.last_epoch = item.created_utc

    def save(self, key, item):
        json_ready = self.praw_to_dict(item)
        body = zlib.compress(str.encode(dumps(json_ready)), level=9)
        self.client.put_object(Bucket=s3_bucket_name, Key=key, Body=body)
        print(f"{self.name} archived {key}")

    def is_item_ok(self, item, keys):
        for key in keys:
            found = False
            for item_key, ignore in item.__dict__.items():
                if key == item_key:
                    found = True
            if not found:
                self.logger.critical(f"{key} not found in item from {self.name}")
                return False
        return True

    def run(self):
        while True:
            time.sleep(random.randint(0, 15))
            try:
                self.client = get_boto3()
                self.reddit = get_praw()
                self.implement_run()
            except Exception as e:
                self.logger.warning(f"{self.name} caught exception {e}, restarting")
            time.sleep(random.randint(15, 105))

    def praw_to_dict(self, item):
        j = {k: v for k, v in item.__dict__.items() if not k.startswith("_")}

        # convert - or put a placeholder - for other PRAW objects
        if "author" in item.__dict__.keys():
            if not isinstance(j["author"], str):
                try:
                    j["author"] = j["author"].name
                except Exception:
                    j["author"] = "[deleted]"
        if "subreddit" in item.__dict__.keys():
            if not isinstance(j["subreddit"], str):
                j["subreddit"] = j["subreddit"].display_name

        if "poll_data" in item.__dict__.keys():
            poll_data = item.poll_data
            poll_dict = {}
            for option in poll_data.options:
                if "vote_count" in option.__dict__.keys():
                    poll_dict[option.text] = option.vote_count
                else:
                    poll_dict[option.text] = 0
            j["poll_data"] = poll_dict

        return j

    @abstractmethod
    def implement_run(self):
        pass


_s3_client = None
_s3_client_lock = threading.Lock()


def get_boto3():
    global _s3_client
    if _s3_client is None:
        with _s3_client_lock:
            if _s3_client is None:
                session = boto3.session.Session()
                _s3_client = session.client(
                    "s3",
                    region_name=s3_region_name,
                    endpoint_url=s3_endpoint_url,
                    aws_access_key_id=s3_access_key_id,
                    aws_secret_access_key=s3_secret_key,
                )
    return _s3_client


def get_praw():
    return praw.Reddit(
        client_id=praw_client_id,
        client_secret=praw_client_secret,
        refresh_token=praw_refresh_token,
        user_agent="tweedge/r-archivist",
    )
