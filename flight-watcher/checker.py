#!/usr/bin/env python3
"""
Flight Price Tracker
Scans international destinations from TRV/COK,
finds the cheapest options, and emails a digest.
"""

import os
import json
import smtplib
import yaml
import itertools
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from dataclasses import dataclass, field
from typing import Optional

from fast_flights import FlightData, Passengers, get_flights

# ── State file to track price history ────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(BASE_DIR, "state.json")
CONFIG_FILE = os.path.join(BASE_DIR, "watchlist.yaml")


def load_state() -> dict:
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return json.load(f)
    return {}


def save_state(state: dict):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


# ── Deal dataclass ─────────────────────────────────────────────────────────────
@dataclass
class Deal:
    origin: str
    destination_code: str
    destination_city: str
    destination_country: str
    date: str
    price_inr: int
    airline: str
    departure: str
    arrival: str
    duration: str
    stops: int
    prev_price: Optional[int] = None

    @property
    def price_change(self) -> str:
        if self.prev_price is None:
            return "🆕 new"
        diff = self.price_inr - self.prev_price
        if diff < -500:
            return f"📉 ₹{abs(diff):,} cheaper"
        elif diff > 500:
            return f"📈 ₹{abs(diff):,} pricier"
        return "≈ same"

    @property
    def state_key(self) -> str:
        return f"{self.origin}-{self.destination_code}-{self.date}"


# ── Load config ────────────────────────────────────────────────────────────────
def load_config() -> dict:
    with open(CONFIG_FILE) as f:
        return yaml.safe_load(f)


# ── Build search dates ─────────────────────────────────────────────────────────
def build_dates(days_ahead: list[int]) -> list[str]:
    today = datetime.utcnow()
    return [(today + timedelta(days=d)).strftime("%Y-%m-%d") for d in days_ahead]


# ── Search one route ───────────────────────────────────────────────────────────
def search_route(origin: str, dest_code: str, date: str, adults: int, seat: str) -> Optional[dict]:
    """Returns the cheapest flight found for this route/date, or None."""
    try:
        result = get_flights(
            flight_data=[FlightData(date=date, from_airport=origin, to_airport=dest_code)],
            trip="one-way",
            seat=seat,
            passengers=Passengers(adults=adults),
            fetch_mode="fallback",
        )
        if not result or not result.flights:
            return None

        # Pick cheapest flight with a valid price
        valid = [f for f in result.flights if f.price]
        if not valid:
            return None

        cheapest = min(valid, key=lambda f: f.price)
        return {
            "price":     cheapest.price,
            "airline":   cheapest.name,
            "departure": cheapest.departure,
            "arrival":   cheapest.arrival,
            "duration":  cheapest.duration,
            "stops":     cheapest.stops,
        }
    except Exception as e:
        print(f"    ⚠️  {origin}→{dest_code} {date}: {e}")
        return None


# ── Build HTML email ───────────────────────────────────────────────────────────
def build_email_html(deals: list[Deal], run_time: str, total_searched: int) -> str:
    rows = ""
    for i, d in enumerate(deals, 1):
        bg = "#f9f9f9" if i % 2 == 0 else "#ffffff"
        change_col = "#888"
        if "cheaper" in d.price_change:
            change_col = "#2a9d2a"
        elif "pricier" in d.price_change:
            change_col = "#c0392b"

        rows += f"""
        <tr style="background:{bg}">
          <td style="padding:10px 8px;font-weight:bold;color:#1a1a6e">#{i}</td>
          <td style="padding:10px 8px">
            <strong>{d.destination_city}</strong><br>
            <span style="color:#666;font-size:12px">{d.destination_country}</span>
          </td>
          <td style="padding:10px 8px;text-align:center">
            <strong style="font-size:16px;color:#1a7a1a">₹{d.price_inr:,}</strong>
          </td>
          <td style="padding:10px 8px;text-align:center;color:{change_col};font-size:12px">{d.price_change}</td>
          <td style="padding:10px 8px;text-align:center;color:#444">{d.origin} → {d.destination_code}</td>
          <td style="padding:10px 8px;text-align:center">{d.date}</td>
          <td style="padding:10px 8px;font-size:12px;color:#555">{d.airline}</td>
          <td style="padding:10px 8px;font-size:12px;color:#555">{d.departure}<br>→ {d.arrival}</td>
          <td style="padding:10px 8px;text-align:center;font-size:12px">{d.duration}</td>
          <td style="padding:10px 8px;text-align:center;font-size:12px">{"Direct" if d.stops == 0 else f"{d.stops} stop"}</td>
        </tr>"""

    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="font-family:Arial,sans-serif;max-width:900px;margin:0 auto;padding:20px;color:#333">

  <div style="background:linear-gradient(135deg,#1a1a6e,#2980b9);padding:24px;border-radius:10px;margin-bottom:24px">
    <h1 style="color:#fff;margin:0;font-size:22px">✈️ Cheapest International Flights</h1>
    <p style="color:#cce;margin:6px 0 0">From TRV / COK &nbsp;·&nbsp; {run_time} IST &nbsp;·&nbsp; {total_searched} routes scanned</p>
  </div>

  <table style="width:100%;border-collapse:collapse;font-size:13px">
    <thead>
      <tr style="background:#1a1a6e;color:#fff">
        <th style="padding:10px 8px">#</th>
        <th style="padding:10px 8px;text-align:left">Destination</th>
        <th style="padding:10px 8px">Price</th>
        <th style="padding:10px 8px">Change</th>
        <th style="padding:10px 8px">Route</th>
        <th style="padding:10px 8px">Date</th>
        <th style="padding:10px 8px;text-align:left">Airline</th>
        <th style="padding:10px 8px;text-align:left">Times</th>
        <th style="padding:10px 8px">Duration</th>
        <th style="padding:10px 8px">Stops</th>
      </tr>
    </thead>
    <tbody>
      {rows}
    </tbody>
  </table>

  <div style="margin-top:20px;padding:14px;background:#f0f7ff;border-radius:8px;font-size:12px;color:#555">
    <strong>💡 Note:</strong> Prices are indicative from Google Flights. Always verify on the airline site before booking.
    This tracker runs on GitHub Actions — no server, completely free.
  </div>

</body>
</html>"""


# ── Send email ─────────────────────────────────────────────────────────────────
def send_email(deals: list[Deal], run_time: str, total_searched: int):
    sender    = os.environ["EMAIL"]
    password  = os.environ["EMAIL_PASS"]
    recipient = os.environ.get("RECIPIENT_EMAIL", sender)

    top_deal  = deals[0]
    subject   = (
        f"✈️ Cheapest: {top_deal.destination_city} ₹{top_deal.price_inr:,} "
        f"({top_deal.origin}→{top_deal.destination_code}, {top_deal.date})"
    )

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = sender
    msg["To"]      = recipient

    html_body = build_email_html(deals, run_time, total_searched)
    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender, password)
        server.send_message(msg)

    print(f"📧 Email sent → {recipient}")
    print(f"   Subject: {subject}")


# ── Main ───────────────────────────────────────────────────────────────────────
def main():
    config       = load_config()
    settings     = config["settings"]
    excluded     = set(config.get("excluded_countries", []))
    destinations = [
        d for d in config["destinations"]
        if d["country_iso"] not in excluded
    ]
    origins      = settings["origins"]
    dates        = build_dates(settings["days_ahead"])
    threshold    = settings["price_threshold_inr"]
    top_n        = settings["top_results"]
    seat         = settings["seat"]
    adults       = settings["adults"]

    state        = load_state()
    all_deals: list[Deal] = []

    total_routes = len(origins) * len(destinations) * len(dates)
    searched     = 0

    print(f"\n🔍 Scanning {total_routes} route×date combinations")
    print(f"   Origins: {', '.join(origins)}")
    print(f"   Dates: {', '.join(dates)}")
    print(f"   Destinations: {len(destinations)} (excluding {', '.join(excluded)})")
    print()

    for origin, dest, date in itertools.product(origins, destinations, dates):
        dest_code = dest["code"]
        label     = f"{origin}→{dest_code} {date}"
        print(f"  Checking {label} ...", end="", flush=True)

        result = search_route(origin, dest_code, date, adults, seat)
        searched += 1

        if result is None:
            print(" no result")
            continue

        price     = result["price"]
        state_key = f"{origin}-{dest_code}-{date}"
        prev      = state.get(state_key)

        print(f" ₹{price:,}" + (f" (prev ₹{prev:,})" if prev else " (new)"))

        # Update state
        state[state_key] = price

        if price <= threshold:
            all_deals.append(Deal(
                origin            = origin,
                destination_code  = dest_code,
                destination_city  = dest["city"],
                destination_country = dest["country"],
                date              = date,
                price_inr         = price,
                airline           = result["airline"],
                departure         = result["departure"],
                arrival           = result["arrival"],
                duration          = result["duration"],
                stops             = result["stops"],
                prev_price        = prev,
            ))

    save_state(state)
    print(f"\n✅ Done. {searched} routes scanned, {len(all_deals)} deals under ₹{threshold:,}")

    if not all_deals:
        print("😶 No deals under threshold — no email sent.")
        return

    # Sort by price, keep top N
    all_deals.sort(key=lambda d: d.price_inr)
    top_deals = all_deals[:top_n]

    run_time = (datetime.utcnow() + timedelta(hours=5, minutes=30)).strftime("%d %b %Y %H:%M")
    send_email(top_deals, run_time, searched)


if __name__ == "__main__":
    main()
