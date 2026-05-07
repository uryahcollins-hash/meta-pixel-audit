import argparse
from datetime import datetime
from config import get_config
from api_client import init_client
from checkpoint import load_checkpoint, reset_checkpoint
from traversal import run_traversal
from flags import get_orphaned_pixels, get_deprecated_accounts
from exporter import export
from logger import AuditLogger

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="Clear checkpoint and start fresh")
    args = parser.parse_args()

    if args.reset:
        reset_checkpoint()

    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    excel_file = f"meta_pixel_audit_{timestamp}.xlsx"
    log_file = f"audit_log_{timestamp}.txt"

    config = get_config()
    init_client(config["base_url"], config["access_token"])
    logger = AuditLogger(timestamp)
    checkpoint = load_checkpoint()

    businesses, pixels_by_biz, agencies, accounts, account_pixels = run_traversal(
        config["business_ids"], checkpoint, logger
    )

    orphaned = get_orphaned_pixels(pixels_by_biz, accounts)
    deprecated = get_deprecated_accounts(accounts)

    logger.set_counts(
        businesses=len(businesses),
        pixels=len(pixels_by_biz),
        agencies=len(agencies),
        accounts=len(accounts),
        account_pixels=len(account_pixels),
        orphaned_pixels=len(orphaned),
        deprecated_accounts=len(deprecated),
    )

    export(excel_file, businesses, pixels_by_biz, agencies, accounts, account_pixels, orphaned, deprecated)
    logger.write(log_file)
    print("\nAudit complete.")

if __name__ == "__main__":
    main()
