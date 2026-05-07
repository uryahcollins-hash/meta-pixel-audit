from typing import List


def get_orphaned_pixels(pixels_by_biz, accounts):
    linked_pixel_ids = {r["pixel_id"] for r in accounts}
    return [r for r in pixels_by_biz if r["pixel_id"] not in linked_pixel_ids]

def get_deprecated_accounts(accounts):
    return [r for r in accounts if r.get("is_deprecated")]


def run_flags(businesses, pixels_by_biz, agencies, accounts, account_pixels) -> List[dict]:
    flags = []

    # -- Businesses ------------------------------------------------------
    for biz in businesses:
        if biz.get("is_hidden"):
            flags.append(_flag(
                "business", biz["business_id"], biz["business_id"],
                "BUSINESS_IS_HIDDEN", f"Business '{biz.get('name')}' is marked hidden"
            ))

    # -- Pixels (step 2) -------------------------------------------------
    for px in pixels_by_biz:
        if not px.get("last_fired_time"):
            flags.append(_flag(
                "pixel", px["pixel_id"], px["business_id"],
                "PIXEL_NEVER_FIRED", f"Pixel '{px.get('pixel_name')}' has no last_fired_time"
            ))

        if px.get("owner_business_id") and str(px["owner_business_id"]) != str(px["business_id"]):
            flags.append(_flag(
                "pixel", px["pixel_id"], px["business_id"],
                "PIXEL_OWNER_MISMATCH",
                f"Pixel owned by '{px.get('owner_business_name')}' ({px['owner_business_id']}), "
                f"not business {px['business_id']}"
            ))

    # -- Agencies (step 3) -----------------------------------------------
    for ag in agencies:
        if ag.get("is_hidden"):
            flags.append(_flag(
                "agency", ag["business_id"], ag["pixel_id"],
                "SHARED_AGENCY_HIDDEN",
                f"Agency '{ag.get('business_name')}' ({ag['business_id']}) is hidden"
            ))

    # -- Accounts (step 4) -----------------------------------------------
    for ac in get_deprecated_accounts(accounts):
        flags.append(_flag(
            "account", ac["account_id"], ac["pixel_id"],
            "SHARED_ACCOUNT_INACTIVE",
            f"Account '{ac.get('account_name')}' has status {ac.get('account_status')}"
        ))

    for px in get_orphaned_pixels(pixels_by_biz, accounts):
        flags.append(_flag(
            "pixel", px["pixel_id"], px["business_id"],
            "PIXEL_HAS_NO_SHARED_ACCOUNTS",
            f"Pixel '{px.get('pixel_name')}' is not shared with any ad account"
        ))

    # -- Account pixels (step 5) -----------------------------------------
    for ap in account_pixels:
        if ap.get("is_orphaned"):
            flags.append(_flag(
                "account_pixel", ap["pixel_id"], ap["account_id"],
                "ORPHANED_PIXEL_ON_ACCOUNT",
                f"Pixel '{ap.get('pixel_name')}' ({ap['pixel_id']}) on account {ap['account_id']} "
                f"not found in any business pixel list"
            ))

        if not ap.get("last_fired_time"):
            flags.append(_flag(
                "account_pixel", ap["pixel_id"], ap["account_id"],
                "ACCOUNT_PIXEL_NEVER_FIRED",
                f"Pixel '{ap.get('pixel_name')}' on account {ap['account_id']} has no last_fired_time"
            ))

    return flags


def _flag(entity_type: str, entity_id: str, parent_id: str, code: str, detail: str) -> dict:
    return {
        "entity_type": entity_type,
        "entity_id": str(entity_id),
        "parent_id": str(parent_id),
        "flag_code": code,
        "detail": detail,
    }
