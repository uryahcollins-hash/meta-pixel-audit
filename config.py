import os
from dotenv import load_dotenv

load_dotenv()

def get_config():
    token = os.getenv("META_ACCESS_TOKEN")
    raw_ids = os.getenv("BUSINESS_IDS", "")

    if not token:
        raise EnvironmentError("META_ACCESS_TOKEN is not set.")
    if not raw_ids:
        raise EnvironmentError("BUSINESS_IDS is not set.")

    business_ids = [b.strip() for b in raw_ids.split(",") if b.strip()]

    return {
        "access_token": token,
        "business_ids": business_ids,
        "api_version": "v19.0",
        "base_url": "https://graph.facebook.com/v19.0",
    }
