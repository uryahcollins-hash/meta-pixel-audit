import streamlit as st
import pandas as pd
from datetime import datetime
from api_client import init_client
from checkpoint import load_checkpoint, reset_checkpoint
from traversal import run_traversal
from flags import get_orphaned_pixels, get_deprecated_accounts
from exporter import export
from logger import AuditLogger


def _show_results(businesses, pixels_by_biz, agencies,
                  accounts, account_pixels, orphaned, deprecated, timestamp):
    st.success(f"Done — {len(pixels_by_biz)} pixels, {len(accounts)} accounts")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Pixels",             len(pixels_by_biz))
    col2.metric("Accounts",           len(accounts))
    col3.metric("Orphaned Pixels",    len(orphaned))
    col4.metric("Deprecated Accounts", len(deprecated))

    tab1, tab2, tab3, tab4 = st.tabs(["Pixels", "Accounts", "Orphaned", "Deprecated"])
    with tab1:
        st.dataframe(pd.DataFrame(pixels_by_biz) if pixels_by_biz else pd.DataFrame())
    with tab2:
        st.dataframe(pd.DataFrame(accounts) if accounts else pd.DataFrame())
    with tab3:
        st.dataframe(pd.DataFrame(orphaned) if orphaned else pd.DataFrame())
    with tab4:
        st.dataframe(pd.DataFrame(deprecated) if deprecated else pd.DataFrame())

    xlsx_file = f"meta_pixel_audit_{timestamp}.xlsx"
    export(xlsx_file, businesses, pixels_by_biz, agencies,
           accounts, account_pixels, orphaned, deprecated)
    with open(xlsx_file, "rb") as f:
        st.download_button(
            "Download Excel",
            f,
            file_name=xlsx_file,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )


# ── Page setup ─────────────────────────────────────────────────
st.set_page_config(page_title="Meta Pixel Audit", layout="wide")
st.title("Meta Pixel Audit")

mode = st.radio("Data source", ["Live API", "Upload CSV"])

# ── LIVE API MODE ──────────────────────────────────────────────
if mode == "Live API":
    token   = st.text_input("Access Token", type="password")
    biz_ids = st.text_input("Business IDs (comma-separated)", placeholder="123456789,987654321")
    reset   = st.checkbox("Reset checkpoint")

    if st.button("Run Audit"):
        if not token or not biz_ids:
            st.error("Token and Business IDs are required.")
        else:
            cfg = {
                "access_token": token,
                "business_ids": [b.strip() for b in biz_ids.split(",") if b.strip()],
                "base_url": "https://graph.facebook.com/v19.0",
            }
            init_client(cfg["base_url"], cfg["access_token"])
            if reset:
                reset_checkpoint()

            timestamp  = datetime.now().strftime("%Y-%m-%d_%H%M%S")
            logger     = AuditLogger(timestamp)
            checkpoint = load_checkpoint()

            with st.spinner("Running traversal — this may take a few minutes..."):
                businesses, pixels_by_biz, agencies, accounts, account_pixels = run_traversal(
                    cfg["business_ids"], checkpoint, logger
                )

            orphaned   = get_orphaned_pixels(pixels_by_biz, accounts)
            deprecated = get_deprecated_accounts(accounts)

            if logger.errors:
                st.warning(f"{len(logger.errors)} error(s) during traversal — check the Errors tab.")
                with st.expander("Errors"):
                    st.dataframe(pd.DataFrame(logger.errors))

            _show_results(businesses, pixels_by_biz, agencies,
                          accounts, account_pixels, orphaned, deprecated, timestamp)

# ── CSV UPLOAD MODE ────────────────────────────────────────────
else:
    st.markdown("Upload CSVs matching the column structure from a previous audit export.")
    pixels_file   = st.file_uploader("Pixels CSV",   type="csv")
    accounts_file = st.file_uploader("Accounts CSV", type="csv")

    if pixels_file and accounts_file:
        pixels_by_biz = pd.read_csv(pixels_file).to_dict("records")
        accounts      = pd.read_csv(accounts_file).to_dict("records")
        orphaned      = get_orphaned_pixels(pixels_by_biz, accounts)
        deprecated    = get_deprecated_accounts(accounts)
        timestamp     = datetime.now().strftime("%Y-%m-%d_%H%M%S")

        _show_results([], pixels_by_biz, [], accounts, [], orphaned, deprecated, timestamp)
