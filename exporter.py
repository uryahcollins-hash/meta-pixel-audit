import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)

def _style_sheet(ws):
    for cell in ws[1]:
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center")
    ws.freeze_panes = "A2"
    for col in ws.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(max_len + 4, 50)

def build_summary(pixels_by_biz, accounts, orphaned, deprecated):
    import pandas as pd
    px_df = pd.DataFrame(pixels_by_biz) if pixels_by_biz else pd.DataFrame(columns=["pixel_id","business_id"])
    ac_df = pd.DataFrame(accounts) if accounts else pd.DataFrame(columns=["pixel_id","business_id"])
    if not px_df.empty and not ac_df.empty:
        pivot = ac_df.pivot_table(index="pixel_id", columns="business_id", aggfunc="size", fill_value=0).reset_index()
    else:
        pivot = pd.DataFrame({"pixel_id": [], "note": ["No data"]})
    summary_meta = pd.DataFrame([
        {"metric": "Total pixels", "value": len(px_df)},
        {"metric": "Total ad accounts", "value": len(ac_df)},
        {"metric": "Orphaned pixels", "value": len(orphaned)},
        {"metric": "Deprecated accounts", "value": len(deprecated)},
    ])
    return summary_meta, pivot

def export(filename, businesses, pixels_by_biz, agencies, accounts, account_pixels, orphaned, deprecated):
    dfs = {
        "Business_Orgs":      pd.DataFrame(businesses),
        "Pixels_By_Business": pd.DataFrame(pixels_by_biz),
        "Shared_Agencies":    pd.DataFrame(agencies),
        "Shared_Accounts":    pd.DataFrame(accounts),
        "Account_Pixels":     pd.DataFrame(account_pixels),
        "Orphaned_Pixels":    pd.DataFrame(orphaned),
        "Deprecated_Accounts": pd.DataFrame(deprecated),
    }
    summary_meta, pivot = build_summary(pixels_by_biz, accounts, orphaned, deprecated)

    with pd.ExcelWriter(filename, engine="openpyxl") as writer:
        summary_meta.to_excel(writer, sheet_name="Summary", index=False, startrow=0)
        pivot.to_excel(writer, sheet_name="Summary", index=False, startrow=len(summary_meta) + 3)
        for sheet_name, df in dfs.items():
            df.to_excel(writer, sheet_name=sheet_name, index=False)

    wb = load_workbook(filename)
    for ws in wb.worksheets:
        _style_sheet(ws)
    wb.save(filename)
    print(f"Excel saved: {filename}")
