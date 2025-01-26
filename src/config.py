from os import getenv

praw_token_scope = "edit,flair,modcontributors,modflair,modlog,modposts,modtraffic,wikiedit,wikiread,submit,report,read"


try:
    praw_client_id = getenv("PRAW_CLIENT_ID")
    praw_client_secret = getenv("PRAW_CLIENT_SECRET")
    praw_refresh_token = getenv("PRAW_REFRESH_TOKEN")
    s3_bucket_name = getenv("S3_BUCKET")
    s3_region_name = getenv("S3_REGION")
    s3_endpoint_url = getenv("S3_ENDPOINT_URL")
    s3_access_key_id = getenv("S3_ACCESS_KEY_ID")
    s3_secret_key = getenv("S3_SECRET_KEY")
    heartbeat_url = getenv("HEARTBEAT_URL")
except Exception as e:
    print("Not all required environment keys are set, see config, quitting")
    exit(1)
