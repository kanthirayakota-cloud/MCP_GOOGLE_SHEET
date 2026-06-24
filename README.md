# Google Sheets MCP Server — HathAI

A Python MCP (Model Context Protocol) server that connects Claude Desktop directly to Google Sheets. Built as part of the HathaChaiWala AI Readiness implementation — allows the shop owner to check and update inventory via voice or text commands in Claude Desktop, without opening a spreadsheet.

---

## What Was Built

A lightweight Python MCP server using `gspread` and Google's service account authentication. Once registered in Claude Desktop, it exposes four tools that Claude can call to read, update, and append rows in any Google Sheet the service account has access to.

---

## Architecture

```
Claude Desktop (voice or text command)
        │
        ▼
  google-sheets MCP server  (main.py)
        │  uv runtime, gspread + google-auth
        ▼
  Google Sheets API
        │  service account auth (no browser login)
        ▼
  HathaChaiWala_Inventory  (Google Sheet)
```

---

## Google Sheet Structure

**Spreadsheet name:** `HathaChaiWala_Inventory`

| Column | Description |
|---|---|
| Timestamp | When the entry was recorded |
| Item Name | Stock item (Milk, Sugar, Tea Powder, Gas, etc.) |
| Available Stock | Current quantity |
| Current Stock | Unit of measure (Litres, Kgs, Cylinders, etc.) |

Current items: Milk (Litres), Sugar (Kgs), Tea Powder (Kgs)

---

## MCP Tools

| Tool | What it does |
|---|---|
| `read_sheet` | Read all rows from a worksheet |
| `update_item` | Find an item by name and update a column |
| `append_row` | Append a new row |
| `list_sheets` | List all worksheet tabs |
| `check_reorders` | Check stock against thresholds — auto-emails supplier if any item is low |

---

## Setup

### 1. Google Cloud — Service Account

1. Go to [console.cloud.google.com](https://console.cloud.google.com) → project `hathai`
2. Enable **Google Sheets API** and **Google Drive API**
3. **IAM & Admin → Service Accounts → Create Service Account**
   - Name: `hathai-sheets`
4. Click the service account → **Keys → Add Key → JSON** → download
5. Rename the file to `gcp-service-account.json` and move it to `~/`
6. **Share your Google Sheet** with `hathai-sheets@hathai.iam.gserviceaccount.com` as **Editor**

> The service account email for this project is: `hathai-sheets@hathai.iam.gserviceaccount.com`

### 2. Claude Desktop Config

Add this entry to `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
"google-sheets": {
  "command": "/opt/homebrew/anaconda3/bin/uv",
  "args": [
    "run",
    "--with", "mcp[cli]",
    "--with", "gspread",
    "--with", "google-auth",
    "mcp",
    "run",
    "/Users/krayakota/development/HathAI/mcp_google_sheets/main.py"
  ],
  "env": {
    "GOOGLE_SERVICE_ACCOUNT": "/Users/krayakota/gcp-service-account.json"
  }
}
```

Quit and reopen Claude Desktop after saving.

### 3. Voice Commands (macOS)

Enable macOS Dictation: **System Settings → Keyboard → Dictation → On**
- Shortcut: press **Fn Fn** to start, **Fn** to stop
- Language: English (Australia)

---

## Example Commands in Claude Desktop

```
Check the current stock levels in HathaChaiWala_Inventory

Update the milk stock in HathaChaiWala_Inventory to 4 litres

Add a new row to HathaChaiWala_Inventory for Gas with 2 cylinders available

Show me all worksheets in HathaChaiWala_Inventory
```

---

## Reorder Alerts — Email to Supplier

When `check_reorders` is called, it reads the sheet, compares stock against the thresholds below, and automatically emails the supplier if anything is low.

**Supplier email:** `ranjitharvsk@gmail.com`
**Sent from:** `kanthirayakota@gmail.com` (via Gmail SMTP + App Password)

| Item | Reorder threshold | Auto-order quantity |
|---|---|---|
| Milk | < 5 Litres | 10 Litres |
| Tea Powder | < 1 Kg | 2 Kgs |
| Sugar | < 2 Kgs | 5 Kgs |

**Trigger it in Claude Desktop:**
> *"Check HathaChaiWala_Inventory and send reorder alerts if needed"*

Claude reads the sheet, identifies low items, sends the email, and reports back what was triggered.

### Gmail App Password Setup

1. Go to [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
2. Name it `HathAI MCP` → copy the 16-character password
3. Open `~/Library/Application Support/Claude/claude_desktop_config.json`
4. Replace `REPLACE_WITH_APP_PASSWORD` with the actual password
5. Quit and reopen Claude Desktop

---

## Files

```
mcp_google_sheets/
├── main.py          # MCP server — 4 tools for read/update/append/list
└── README.md        # This file

~/gcp-service-account.json    # Service account key — never commit to git
```

---

## Dependencies

| Package | Purpose |
|---|---|
| `mcp[cli]` | MCP server framework |
| `gspread` | Google Sheets Python client |
| `google-auth` | Service account authentication |

All installed at runtime via `uv --with` — no separate install step needed.
