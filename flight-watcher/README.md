# ✈️ International Flight Price Tracker

Watches cheapest international fares from **Thiruvananthapuram (TRV)** and **Kochi (COK)** across 50+ destinations worldwide. Runs free on GitHub Actions 4× per day. Emails you a ranked digest when deals are found.

No server. No API key. No credit card. Just push to GitHub.

---

## 🚀 Setup (one-time, ~5 minutes)

### 1. Create a GitHub repo

Create a **public** repo (free Actions minutes are more generous on public repos).
Upload all files from this folder into it.

### 2. Add Gmail secrets

You need a [Gmail App Password](https://myaccount.google.com/apppasswords) (not your real password).

Go to your repo → **Settings → Secrets and variables → Actions → New repository secret**

| Secret name        | Value                                        |
|--------------------|----------------------------------------------|
| `EMAIL`            | your Gmail address (`you@gmail.com`)         |
| `EMAIL_PASS`       | 16-character Gmail App Password              |
| `RECIPIENT_EMAIL`  | where to send alerts (can be same as EMAIL)  |

> **Get an App Password:** Google Account → Security → 2-Step Verification → App Passwords → Create one for "Mail"

### 3. Enable Actions

Go to your repo → **Actions** tab → click **"I understand my workflows, go ahead and enable them"**

### 4. Test it immediately

Go to **Actions → ✈️ Flight Price Tracker → Run workflow** → click the green button.
Watch the logs live. You should get an email within ~3 minutes.

---

## ⚙️ Customising your watchlist

Everything is in **`watchlist.yaml`**. Edit and push — no code changes needed.

```yaml
settings:
  price_threshold_inr: 25000   # Only email when cheapest deal is under this
  top_results: 10              # How many deals to include in the email
  days_ahead: [14, 21, 30, 45, 60]  # Which departure dates to check
  adults: 2                    # Passenger count

excluded_countries:
  - TH   # Add/remove country ISO codes here
  - MY
  # etc.

destinations:
  # Add any IATA code you want to track
  - { code: MLE, city: "Malé", country: "Maldives", country_iso: MV }
```

---

## 📧 What the email looks like

A ranked table of cheapest deals, showing:
- Destination city & country
- Price in ₹
- Price change vs last check (📉 cheaper / 📈 pricier / 🆕 new)
- Route (TRV→DXB or COK→DXB etc.)
- Travel date
- Airline, departure/arrival times, duration, stops

---

## 🕐 Schedule

Runs 4× daily at approx **8:00 AM, 2:00 PM, 8:00 PM, 2:00 AM IST**.

GitHub Actions free tier gives **2,000 minutes/month** on public repos.
Each run takes ~2–4 minutes → ~480 minutes/month → well within free tier.

To change the schedule, edit `.github/workflows/flight-check.yml` and modify the cron lines.

---

## 📁 File structure

```
.
├── checker.py                        # Main script
├── watchlist.yaml                    # Your config & destination list
├── requirements.txt                  # Python deps
├── state.json                        # Auto-updated price history (don't edit)
└── .github/
    └── workflows/
        └── flight-check.yml          # GitHub Actions schedule
```

---

## ⚠️ Notes

- `fast-flights` reverse-engineers Google Flights' Protobuf URL params. It's fast and doesn't need a browser, but it's technically scraping Google. Personal/non-commercial use is generally tolerated.
- If prices suddenly stop appearing, run `pip install --upgrade fast-flights` and push.
- Prices are one-way, economy, for the configured number of adults.
- Always verify the final price on the airline's website before booking.
