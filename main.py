import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime

import gspread
from google.oauth2.service_account import Credentials
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Google Sheets")

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

# Reorder thresholds for Hatha Chai Wala (Stage 7 of business process)
REORDER_RULES = {
    "Milk":       {"threshold": 5,  "unit": "Litres", "order_qty": "10 Litres"},
    "Tea Powder": {"threshold": 1,  "unit": "Kgs",    "order_qty": "2 Kgs"},
    "Sugar":      {"threshold": 2,  "unit": "Kgs",    "order_qty": "5 Kgs"},
}

SUPPLIER_EMAIL = "ranjitharvsk@gmail.com"
SHOP_NAME      = "Hatha Chai Wala"


def _client():
    path = os.environ.get("GOOGLE_SERVICE_ACCOUNT", os.path.expanduser("~/gcp-service-account.json"))
    creds = Credentials.from_service_account_file(path, scopes=SCOPES)
    return gspread.authorize(creds)


def _send_email(subject: str, body: str) -> str:
    gmail_address  = os.environ.get("GMAIL_ADDRESS")
    gmail_password = os.environ.get("GMAIL_APP_PASSWORD")

    if not gmail_address or not gmail_password:
        return "Email not sent — GMAIL_ADDRESS or GMAIL_APP_PASSWORD not set in environment."

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = gmail_address
    msg["To"]      = SUPPLIER_EMAIL
    msg.attach(MIMEText(body, "plain"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(gmail_address, gmail_password)
        server.sendmail(gmail_address, SUPPLIER_EMAIL, msg.as_string())

    return f"Email sent to {SUPPLIER_EMAIL}"


# ── Tools ─────────────────────────────────────────────────────────────────────

@mcp.tool()
def read_sheet(spreadsheet_name: str, worksheet: str = "Sheet1") -> str:
    """Read all rows from a Google Sheet worksheet."""
    ws = _client().open(spreadsheet_name).worksheet(worksheet)
    return str(ws.get_all_records())


@mcp.tool()
def append_row(spreadsheet_name: str, values: list, worksheet: str = "Sheet1") -> str:
    """Append a new row of values to a Google Sheet."""
    ws = _client().open(spreadsheet_name).worksheet(worksheet)
    ws.append_row(values)
    return f"Row added: {values}"


@mcp.tool()
def update_item(spreadsheet_name: str, search_value: str, column_to_update: int, new_value: str, worksheet: str = "Sheet1") -> str:
    """Find a row by a value in column 1 and update a specific column in that row."""
    ws = _client().open(spreadsheet_name).worksheet(worksheet)
    cell = ws.find(search_value)
    if not cell:
        return f"'{search_value}' not found in the sheet."
    ws.update_cell(cell.row, column_to_update, new_value)
    return f"Updated '{search_value}' — column {column_to_update} is now '{new_value}'"


@mcp.tool()
def list_sheets(spreadsheet_name: str) -> str:
    """List all worksheet tabs in a spreadsheet."""
    sheets = _client().open(spreadsheet_name).worksheets()
    return str([s.title for s in sheets])


@mcp.tool()
def check_reorders(spreadsheet_name: str, worksheet: str = "Sheet1") -> str:
    """
    Check inventory against reorder thresholds.
    If any item is low, send a reorder email to the supplier automatically.
    """
    ws   = _client().open(spreadsheet_name).worksheet(worksheet)
    rows = ws.get_all_records()

    low_items = []
    for row in rows:
        item  = str(row.get("Item Name", "")).strip()
        stock = row.get("Available Stock", 0)
        unit  = str(row.get("Current Stock", "")).strip()

        if item in REORDER_RULES:
            rule = REORDER_RULES[item]
            try:
                if float(stock) < rule["threshold"]:
                    low_items.append({
                        "item":      item,
                        "current":   f"{stock} {unit}",
                        "threshold": f"{rule['threshold']} {rule['unit']}",
                        "order_qty": rule["order_qty"],
                    })
            except (ValueError, TypeError):
                pass

    if not low_items:
        lines = [f"  {r['Item Name']}: {r['Available Stock']} {r['Current Stock']}" for r in rows]
        return "All items are above reorder thresholds. No email sent.\n\nCurrent stock:\n" + "\n".join(lines)

    # Build email
    date_str = datetime.now().strftime("%d %B %Y")
    lines = []
    for i in low_items:
        lines.append(f"  - {i['item']}: currently {i['current']} (reorder at {i['threshold']}) — please send {i['order_qty']}")

    body = f"""Dear Supplier,

This is an automated reorder alert from {SHOP_NAME}.

The following items have dropped below their reorder threshold and need to be restocked urgently:

{chr(10).join(lines)}

Please arrange delivery at your earliest convenience.

Thank you,
{SHOP_NAME}
Date: {date_str}
"""

    result = _send_email(
        subject=f"Reorder Alert — {SHOP_NAME} ({date_str})",
        body=body,
    )

    summary = "\n".join([f"  🔴 {i['item']}: {i['current']} (below {i['threshold']})" for i in low_items])
    return f"Reorder alert triggered for:\n{summary}\n\n{result}"


if __name__ == "__main__":
    mcp.run()
