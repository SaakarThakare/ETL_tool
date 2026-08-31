# Field Mapper — MySQL Backend Setup

This lets the Field Mapper tool pull company/sector data from a real MySQL database
instead of the fixed data baked into the HTML file. If this server isn't running,
the tool automatically falls back to the built-in data — nothing breaks either way.

## 1. Install MySQL (via XAMPP — easiest on Windows)

1. Download XAMPP from https://www.apachefriends.org/ and install it.
2. Open the **XAMPP Control Panel** → click **Start** next to **MySQL**.
3. Click **Admin** next to MySQL — this opens phpMyAdmin in your browser.

## 2. Create the database

**Option A (phpMyAdmin, easiest):**
1. In phpMyAdmin, click **Import** in the top menu.
2. Choose the file `schema.sql` from this folder.
3. Click **Go**.

**Option B (command line):**
```
cd path\to\xampp\mysql\bin
mysql -u root -p < path\to\schema.sql
```
(XAMPP's default root password is blank — just press Enter when prompted.)

## 3. Install Python dependencies

```
pip install -r requirements.txt --break-system-packages
```

## 4. Import your company data

```
python import_companies.py "C:\Users\SaakarThakare\Downloads\Unique_Companies.xlsx"
```

This reads your Excel file and loads it into the `companies` table — including
computing the same acronym-matching logic used in the HTML tool (e.g. "SBI" for
"State Bank of India"), skipping any acronym that's ambiguous across companies.

Re-run this any time you want to refresh the data — it clears and reloads the table.

## 5. Start the API server

```
python app.py
```

You should see:
```
* Running on http://127.0.0.1:5001
```

Leave this window open while you use the Field Mapper.

## 6. Open the Field Mapper HTML

Open `zoho_field_mapper.html` as usual, and click **Run matching**. Watch the status
line under Step 2 — it will say either:

- **"Connected to local MySQL (X companies in DB)..."** — it found your server and is using live data.
- **"Using built-in company reference data (no local MySQL server detected)..."** — the server
  isn't running, or the browser couldn't reach it, so it's using the embedded fallback instead.

## Adding manual overrides via the database (optional)

Instead of editing the "company & sector overrides" box in the HTML, you can now add
overrides directly via the API:

```
POST http://127.0.0.1:5001/api/overrides
Content-Type: application/json

{
  "aliases": ["JioStar", "JioHotstar", "JioStar Network", "JioStarSIPL", "Jiostar"],
  "canonical": "JioStar",
  "sector": "Digital Entertainment"
}
```

You can send this with a tool like Postman, or a simple `curl` command, or just keep
using the HTML box — both work simultaneously (the HTML box's rules apply after the
database lookup, so either approach is fine).

## Sharing this with teammates

Right now this only works on **your machine** — `127.0.0.1` always means "this computer,"
so a teammate's browser can't reach your MySQL server this way. To make this work across
your team, you'd need to either:

- Run this Flask server on a shared machine everyone can reach on your office network
  (replace `127.0.0.1` with that machine's actual network IP in both `app.py` and the
  `MYSQL_API_BASE` constant near the top of the HTML file's `<script>` section), or
- Host MySQL + this API on a proper server (cloud VM, company server, etc.) with a real
  address, and update `MYSQL_API_BASE` in the HTML to point there instead.

Either way, the embedded fallback data means the tool keeps working for everyone even
before you get that far.
