# cron-expression-explainer

Turn a cron expression into plain English — and list its next run times.

Zero dependencies, Python 3 standard library only. No cron daemon needed.

## Usage

```bash
python3 cron_explain.py "*/15 9-17 * * 1-5"
# Runs every 15 minutes between 9:00 and 17:59 on Monday, Tuesday,
# Wednesday, Thursday and Friday.

python3 cron_explain.py "0 0 1 * *" --next 3
# Runs at 00:00 on day 1 of the month.
#   -> 2027-01-01 00:00 (Friday)
#   -> 2027-02-01 00:00 (Monday)
#   -> 2027-03-01 00:00 (Monday)

python3 cron_explain.py "30 2 * * 0" --from "2026-12-06 00:00" --next 2
```

## Options

| Flag | Meaning |
| --- | --- |
| `expression` | A 5-field cron expression, in quotes |
| `--next N` | Also list the next N run times |
| `--from "YYYY-MM-DD HH:MM"` | Reference time for `--next` (default: now) |

## Supported syntax

5 fields: `minute hour day-of-month month day-of-week`.

- `*` — every value
- `*/15` — every 15th value
- `9-17` — a range
- `1,15` — a list
- `1-30/5` — a stepped range
- Names: `jan`–`dec`, `sun`–`sat` (Sunday is `0` or `7`)

When both day-of-month and day-of-week are restricted, classic cron
semantics apply: the job runs when **either** matches.

## Examples

| Expression | Meaning |
| --- | --- |
| `* * * * *` | Every minute |
| `0 9 * * 1-5` | At 09:00, Monday to Friday |
| `0 0 1 jan,apr,jul,oct *` | At midnight on the 1st of each quarter |
| `30 2 * * 0` | At 02:30 every Sunday |
| `0 12 15 * *` | At noon on the 15th of every month |

## License

MIT — do what you like with it.
