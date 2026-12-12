# datetime
Tools: current_time, date_diff, add_days, tz_convert.
Rules:
- Dates are ISO `YYYY-MM-DD`; datetimes `YYYY-MM-DDTHH:MM`.
- Timezones are IANA names (Asia/Kolkata, America/New_York).
- date_diff returns end minus start in days (negative if reversed).
- tz_convert treats the input as local time in from_tz, DST-aware.
