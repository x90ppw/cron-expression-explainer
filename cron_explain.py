#!/usr/bin/env python3
"""cron-expression-explainer: turn a cron expression into plain English.

Zero dependencies, standard library only.

Usage:
    python3 cron_explain.py "*/15 9-17 * * 1-5"
    python3 cron_explain.py "0 0 1 * *" --next 3
    python3 cron_explain.py "30 2 * * 0" --from "2026-12-06 00:00"

Accepted: 5-field cron expressions (minute hour day-of-month month
day-of-week). Names are allowed (jan-dec, sun-sat). Steps (*/15, 1-30/5),
lists (1,15), ranges (9-17) and combinations (1,15-30/2) all work.
"""

import argparse
import sys
from datetime import datetime, timedelta

MONTH_NAMES = ["jan", "feb", "mar", "apr", "may", "jun",
               "jul", "aug", "sep", "oct", "nov", "dec"]
DOW_NAMES = ["sun", "mon", "tue", "wed", "thu", "fri", "sat"]
FULL_DOW = ["Sunday", "Monday", "Tuesday", "Wednesday",
            "Thursday", "Friday", "Saturday"]
FULL_MONTH = ["January", "February", "March", "April", "May", "June",
              "July", "August", "September", "October", "November",
              "December"]


class CronError(ValueError):
    """Raised when an expression is malformed."""


def _names_to_numbers(token, names):
    """Replace a month/weekday name with its number (jan -> 1, sun -> 0)."""
    low = token.lower()
    if low in names:
        return str(names.index(low) + (1 if names is MONTH_NAMES else 0))
    return token


def parse_field(field, lo, hi, names=None):
    """Parse one cron field into a sorted set of allowed integers.

    `names` maps lowercase names to numbers when the field allows them.
    Returns (values, was_wildcard).
    """
    if field == "*":
        return set(range(lo, hi + 1)), True
    values = set()
    for part in field.split(","):
        step = 1
        if "/" in part:
            base, step_text = part.split("/", 1)
            if not step_text.isdigit() or int(step_text) < 1:
                raise CronError(f"bad step in '{field}'")
            step = int(step_text)
        else:
            base = part
        if base == "*":
            start, end = lo, hi
        elif "-" in base:
            a, b = base.split("-", 1)
            start = _to_number(a, lo, hi, names)
            end = _to_number(b, lo, hi, names)
            if start > end:
                raise CronError(f"reversed range in '{field}'")
        else:
            start = end = _to_number(base, lo, hi, names)
        if start < lo or end > hi:
            raise CronError(f"value out of range in '{field}' ({lo}-{hi})")
        values.update(range(start, end + 1, step))
    return values, False


def _to_number(token, lo, hi, names):
    token = _names_to_numbers(token, names) if names else token
    if not token.lstrip("-").isdigit():
        raise CronError(f"bad value '{token}' (allowed {lo}-{hi})")
    return int(token)


def parse(expression):
    """Parse a 5-field cron expression into a dict of field value sets."""
    fields = expression.strip().split()
    if len(fields) != 5:
        raise CronError(
            f"expected 5 fields, got {len(fields)}: '{expression}'")
    minute, mw = parse_field(fields[0], 0, 59)
    hour, hw = parse_field(fields[1], 0, 23)
    dom, dom_wild = parse_field(fields[2], 1, 31)
    month, month_wild = parse_field(fields[3], 1, 12, MONTH_NAMES)
    dow, dow_wild = parse_field(fields[4], 0, 7, DOW_NAMES)
    dow = {0 if v == 7 else v for v in dow}  # Sunday is 0 and 7
    return {
        "minute": minute, "hour": hour, "dom": dom, "month": month,
        "dow": dow, "dom_wild": dom_wild, "dow_wild": dow_wild,
        "minute_wild": mw, "hour_wild": hw, "month_wild": month_wild,
    }


def _contiguous(vals):
    return vals == list(range(vals[0], vals[-1] + 1))


def _time_phrase(c):
    """Describe the minute+hour part, e.g. 'at 09:30' or 'every 15 minutes'."""
    minutes = sorted(c["minute"])
    hours = sorted(c["hour"])
    full_hours = hours == list(range(24))

    if len(minutes) == 1:
        m = minutes[0]
        if len(hours) == 1:
            return f"at {hours[0]:02d}:{m:02d}"
        if _contiguous(hours):
            return (f"at minute {m} of every hour "
                    f"from {hours[0]} to {hours[-1]}")
        return f"at minute {m} past hours " + ", ".join(map(str, hours))

    diffs = {b - a for a, b in zip(minutes, minutes[1:])}
    if len(diffs) == 1:
        step = diffs.pop()
        if step == 1:
            minute_part = ("every minute" if minutes == list(range(60))
                           else f"every minute from {minutes[0]} "
                                f"to {minutes[-1]}")
        else:
            minute_part = (f"every {step} minutes" if minutes[0] == 0
                           else f"every {step} minutes starting at "
                                f"{minutes[0]}")
    else:
        minute_part = "at minutes " + ", ".join(map(str, minutes))
    if full_hours:
        return minute_part
    if _contiguous(hours):
        return f"{minute_part} between {hours[0]}:00 and {hours[-1]}:59"
    return f"{minute_part} during hours " + ", ".join(map(str, hours))


def _join_words(words):
    if len(words) == 1:
        return words[0]
    return ", ".join(words[:-1]) + " and " + words[-1]


def explain(expression):
    """Return a one-paragraph English explanation of the expression."""
    c = parse(expression)
    parts = ["Runs", _time_phrase(c)]

    dom_restricted = not c["dom_wild"]
    dow_restricted = not c["dow_wild"]
    if dom_restricted and dow_restricted:
        doms = _join_words([str(d) for d in sorted(c["dom"])])
        dows = _join_words([FULL_DOW[d] for d in sorted(c["dow"])])
        parts.append(f"on day {doms} of the month or on {dows}")
    elif dom_restricted:
        doms = _join_words([str(d) for d in sorted(c["dom"])])
        parts.append(f"on day {doms} of the month")
    elif dow_restricted:
        dows = _join_words([FULL_DOW[d] for d in sorted(c["dow"])])
        parts.append(f"on {dows}")

    if not c["month_wild"]:
        months = sorted(c["month"])
        names = [FULL_MONTH[m - 1] for m in months]
        parts.append("in " + (_join_words(names) if len(names) <= 3
                              else ", ".join(names)))
    return " ".join(parts) + "."


def _matches(cron, moment):
    """True when `moment` matches the parsed cron expression."""
    if moment.minute not in cron["minute"]:
        return False
    if moment.hour not in cron["hour"]:
        return False
    if moment.month not in cron["month"]:
        return False
    dom_match = moment.day in cron["dom"]
    dow_match = (moment.weekday() + 1) % 7 in cron["dow"]
    if cron["dom_wild"] and cron["dow_wild"]:
        day_ok = True
    elif cron["dom_wild"]:
        day_ok = dow_match
    elif cron["dow_wild"]:
        day_ok = dom_match
    else:
        day_ok = dom_match or dow_match  # classic cron: either matches
    return day_ok


def next_runs(expression, count=3, start=None):
    """List the next `count` run times after `start` (default: now)."""
    cron = parse(expression)
    moment = (start or datetime.now()).replace(second=0, microsecond=0)
    moment += timedelta(minutes=1)
    runs = []
    limit = moment + timedelta(days=366)
    while len(runs) < count and moment <= limit:
        if _matches(cron, moment):
            runs.append(moment)
        moment += timedelta(minutes=1)
    if len(runs) < count:
        raise CronError("no run found within the next year")
    return runs


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Explain a cron expression in plain English.")
    parser.add_argument("expression", help='e.g. "*/15 9-17 * * 1-5"')
    parser.add_argument("--next", type=int, default=0, metavar="N",
                        help="also list the next N run times")
    parser.add_argument("--from", dest="from_time", metavar="YYYY-MM-DD HH:MM",
                        help="reference time for --next (default: now)")
    args = parser.parse_args(argv)
    try:
        print(explain(args.expression))
        if args.next:
            start = None
            if args.from_time:
                start = datetime.strptime(args.from_time, "%Y-%m-%d %H:%M")
            for run in next_runs(args.expression, args.next, start):
                print("  ->", run.strftime("%Y-%m-%d %H:%M (%A)"))
    except CronError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
