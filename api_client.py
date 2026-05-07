import requests
from tenacity import retry, wait_exponential, stop_after_attempt, retry_if_exception_type

BASE_URL = None
TOKEN = None

def init_client(base_url, token):
    global BASE_URL, TOKEN
    BASE_URL = base_url
    TOKEN = token

def _params(extra=None):
    p = {"access_token": TOKEN}
    if extra:
        p.update(extra)
    return p

@retry(
    wait=wait_exponential(multiplier=2, min=4, max=60),
    stop=stop_after_attempt(5),
    retry=retry_if_exception_type(requests.exceptions.RequestException)
)
def _get(endpoint, params=None):
    url = f"{BASE_URL}/{endpoint}"
    response = requests.get(url, params=_params(params))
    if response.status_code == 429:
        raise requests.exceptions.RequestException("Rate limited")
    response.raise_for_status()
    return response.json()

def paginate(endpoint, params=None):
    results = []
    data = _get(endpoint, params)
    results.extend(data.get("data", []))
    while "paging" in data and "next" in data["paging"]:
        next_url = data["paging"]["next"]
        response = requests.get(next_url)
        response.raise_for_status()
        data = response.json()
        results.extend(data.get("data", []))
    return results

def get_business(business_id):
    return _get(business_id, {"fields": "name,is_hidden"})

def get_pixels_for_business(business_id):
    return paginate(
        f"{business_id}/adspixels",
        {"fields": "id,name,owner_business,last_fired_time,event_stats"}
    )

def get_shared_agencies(pixel_id):
    return paginate(
        f"{pixel_id}/shared_agencies",
        {"fields": "id,name,is_hidden,updated_by"}
    )

def get_shared_accounts(pixel_id, business_id):
    return paginate(
        f"{pixel_id}/shared_accounts",
        {
            "business_id": business_id,
            "fields": "account_id,name,account_status,business,owner{name,id},partner{name,id}"
        }
    )

def get_pixels_for_account(account_id):
    return paginate(
        f"act_{account_id}/adspixels",
        {"fields": "id,name,owner_business,last_fired_time,event_stats"}
    )
