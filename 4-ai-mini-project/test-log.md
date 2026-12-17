# Test Log

| Test # | Input | Expected | Actual (Pass/Fail) | Notes |
|---|---|---|---|---|
| 1 | Normal: upload valid `weather_daily.csv` (or tick "Use sample data") | Preview shows; location and date controls appear; metrics and weekly table display | Pending - run and fill in | |
| 2 | Normal: change location in the sidebar | Date range resets to that location's min/max; metrics, tables and charts update | Pending - run and fill in | |
| 3 | Normal: narrow the date range to one week | Only rows in range are used; total days = days in range | Pending - run and fill in | |
| 4 | Normal: check flags on sample data (rain > 64.5 mm, temp_max > 40 C) | Heavy-rain and heat counts match a manual pandas/Excel check; flagged table lists the same days | Pending - run and fill in | |
| 5 | Normal: generate advisory, then translate to Tamil | Translation shows beside English; same dates; downloads work | Pending - run and fill in | |
| 6 | Edge: range containing the gap dates (e.g. Madurai, full range) | st.warning lists the dates with no reading; no values invented; averages skip them | Pending - run and fill in | |
| 7 | Edge: Thanjavur range containing the 300 mm rain row | Day is flagged heavy rain; "possible data error" warning; charts and AI still work | Pending - run and fill in | |
| 8 | Invalid: empty CSV file (0 bytes, or header only) | st.error and app stops, no crash | Pending - run and fill in | |
| 9 | Invalid: CSV with wrong or missing columns (e.g. no `rain_mm`) | st.error naming the missing columns; app stops | Pending - run and fill in | |
| 10 | Invalid: no GROQ_API_KEY in secrets or .env | Clear st.error about the missing key; app stops | Pending - run and fill in | |

## Prompt change and re-test

**ONE prompt change (ADVISORY_PROMPT):** add the line "Do not mention any date that is not listed in the input."

Test input: same location and date range, same number of days, run 3 times before and 3 times after.

| Run | Before: rejected dates | Before: flag-mention warnings | After: rejected dates | After: flag-mention warnings |
|---|---|---|---|---|
| 1 | Pending - run and fill in | Pending - run and fill in | Pending - run and fill in | Pending - run and fill in |
| 2 | Pending - run and fill in | Pending - run and fill in | Pending - run and fill in | Pending - run and fill in |
| 3 | Pending - run and fill in | Pending - run and fill in | Pending - run and fill in | Pending - run and fill in |

Did the change help? Pending - report honestly after re-testing (including "no visible difference" if that is the result).
