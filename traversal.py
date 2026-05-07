from api_client import (
    get_business, get_pixels_for_business,
    get_shared_agencies, get_shared_accounts,
    get_pixels_for_account
)
from checkpoint import is_done, mark_done

def run_traversal(business_ids, checkpoint, logger):
    businesses, pixels_by_biz, agencies, accounts, account_pixels = [], [], [], [], []

    # Step 1
    print("\nStep 1: Fetching business orgs...")
    for bid in business_ids:
        if is_done(checkpoint, "step1", bid):
            continue
        try:
            biz = get_business(bid)
            businesses.append({
                "business_id": bid,
                "name": biz.get("name"),
                "is_hidden": biz.get("is_hidden", False)
            })
            mark_done(checkpoint, "step1", bid)
            print(f"  Business {bid}: {biz.get('name')}")
        except Exception as e:
            logger.log_error("step1", bid, str(e))

    # Step 2
    print("\nStep 2: Fetching pixels per business...")
    all_pixel_ids = set()
    for bid in business_ids:
        if is_done(checkpoint, "step2", bid):
            continue
        try:
            pixels = get_pixels_for_business(bid)
            for px in pixels:
                all_pixel_ids.add(px["id"])
                pixels_by_biz.append({
                    "business_id": bid,
                    "pixel_id": px.get("id"),
                    "pixel_name": px.get("name"),
                    "owner_business_id": px.get("owner_business", {}).get("id"),
                    "owner_business_name": px.get("owner_business", {}).get("name"),
                    "last_fired_time": px.get("last_fired_time"),
                    "event_stats": str(px.get("event_stats", {}))
                })
            mark_done(checkpoint, "step2", bid)
            print(f"  Business {bid}: {len(pixels)} pixels found")
        except Exception as e:
            logger.log_error("step2", bid, str(e))

    # Step 3
    print("\nStep 3: Fetching shared agencies per pixel...")
    pixel_biz_pairs = set()
    for pid in all_pixel_ids:
        if is_done(checkpoint, "step3", pid):
            continue
        try:
            agency_list = get_shared_agencies(pid)
            for ag in agency_list:
                agencies.append({
                    "pixel_id": pid,
                    "business_id": ag.get("id"),
                    "business_name": ag.get("name"),
                    "is_hidden": ag.get("is_hidden"),
                    "updated_by": str(ag.get("updated_by", {}))
                })
                pixel_biz_pairs.add((pid, ag.get("id")))
            mark_done(checkpoint, "step3", pid)
            print(f"  Pixel {pid}: {len(agency_list)} agencies")
        except Exception as e:
            logger.log_error("step3", pid, str(e))

    # Step 4
    print("\nStep 4: Fetching shared accounts per pixel+business...")
    all_account_ids = set()
    for (pid, bid) in pixel_biz_pairs:
        key = f"{pid}_{bid}"
        if is_done(checkpoint, "step4", key):
            continue
        try:
            accts = get_shared_accounts(pid, bid)
            for ac in accts:
                acct_id = ac.get("account_id")
                all_account_ids.add(acct_id)
                accounts.append({
                    "pixel_id": pid,
                    "business_id": bid,
                    "account_id": acct_id,
                    "account_name": ac.get("name"),
                    "account_status": ac.get("account_status"),
                    "owner_name": ac.get("owner", {}).get("name"),
                    "owner_id": ac.get("owner", {}).get("id"),
                    "partner_name": ac.get("partner", {}).get("name"),
                    "partner_id": ac.get("partner", {}).get("id"),
                    "is_deprecated": ac.get("account_status") != 1
                })
            mark_done(checkpoint, "step4", key)
            print(f"  Pixel {pid} + Biz {bid}: {len(accts)} accounts")
        except Exception as e:
            logger.log_error("step4", key, str(e))

    # Step 5
    print("\nStep 5: Fetching pixels per ad account...")
    pixels_in_step2 = {r["pixel_id"] for r in pixels_by_biz}
    for aid in all_account_ids:
        if is_done(checkpoint, "step5", aid):
            continue
        try:
            acct_pixels = get_pixels_for_account(aid)
            for px in acct_pixels:
                account_pixels.append({
                    "account_id": aid,
                    "pixel_id": px.get("id"),
                    "pixel_name": px.get("name"),
                    "owner_business_id": px.get("owner_business", {}).get("id"),
                    "owner_business_name": px.get("owner_business", {}).get("name"),
                    "last_fired_time": px.get("last_fired_time"),
                    "event_stats": str(px.get("event_stats", {})),
                    "is_orphaned": px.get("id") not in pixels_in_step2
                })
            mark_done(checkpoint, "step5", aid)
            print(f"  Account {aid}: {len(acct_pixels)} pixels")
        except Exception as e:
            logger.log_error("step5", aid, str(e))

    return businesses, pixels_by_biz, agencies, accounts, account_pixels
