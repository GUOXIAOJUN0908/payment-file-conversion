"""Value dates: good days, cut-off times and lead days."""
from datetime import date, datetime, timedelta

from . import PROFILE, table

HOLIDAYS = {(r["calendar"], date.fromisoformat(r["date"])) for r in table("holidays", "config")}
LOADED_TO = date(2027, 3, 31)  # last day covered by config/holidays.csv
HOME = {"SGD": "SG", "USD": "US", "CNY": "CN", "JPY": "JP"}
DAY = timedelta(days=1)


def good(day, ccy):
    """Open in Singapore and in the currency's home country.

    China's make-up working days fall on weekends, when Singapore is closed, so they never count here.
    """
    if day > LOADED_TO:
        raise ValueError("holiday calendar is not loaded for this date")
    return day.weekday() < 5 and not {("SG", day), (HOME[ccy], day)} & HOLIDAYS


def forward(day, ccy):
    while not good(day, ccy):
        day += DAY
    return day


def move(day, n, ccy):
    """n good days later, or earlier when n is negative."""
    step = DAY if n > 0 else -DAY
    for _ in range(abs(n)):
        day += step
        while not good(day, ccy):
            day += step
    return day


def schedule(requested: date, submitted: datetime, rail, ccy):
    """Return (execution date, value date). The requested date is when the beneficiary should have the money."""
    today = submitted.date()
    if rail == "FAST":  # runs all day, every day
        return max(requested, today), max(requested, today)
    rule = PROFILE["rails"][rail if rail in ("GIRO", "RTGS") else f"TT-{ccy}"]
    earliest = forward(today, ccy)
    if earliest == today and submitted.strftime("%H:%M") > rule["cutoff"]:
        earliest = move(today, 1, ccy)
    value = forward(requested, ccy)
    execution = move(value, -rule["lead_days"], ccy)
    if execution < earliest:
        execution = earliest
        value = move(execution, rule["lead_days"], ccy)
    return execution, value
