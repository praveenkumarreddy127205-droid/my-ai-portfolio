"""Weather Report & Farm Advisory - HISTORICAL data analysis only (Streamlit + Pandas + Groq)."""
import json
import os
from datetime import datetime

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

# ----------------------------- Constants -----------------------------
MODEL = "openai/gpt-oss-20b"
HEAVY_RAIN_MM = 64.5
HEAT_C = 40
MAX_ADVISORY_DAYS = 14
SAMPLE_PATH = "data/weather_daily.csv"
REQUIRED_COLS = ["date", "location", "temp_max_c", "temp_min_c", "rain_mm", "humidity_pct", "wind_kmph"]
NUM_COLS = ["temp_max_c", "temp_min_c", "rain_mm", "humidity_pct", "wind_kmph"]
ADV_COLS = ["date", "temp_max_c", "rain_mm", "humidity_pct", "wind_kmph", "heavy_rain", "heat"]
TEXT_KEYS = ["irrigation", "spraying", "outdoor_work"]
LANGUAGES = ["Tamil", "Hindi", "Telugu", "Kannada", "Malayalam", "Marathi", "Bengali"]

# Spraying advice must stay generic: warn if any of these appear (extend as needed).
BLOCKED_TERMS = [
    "chlorpyrifos", "imidacloprid", "cypermethrin", "glyphosate", "mancozeb", "carbendazim",
    "monocrotophos", "endosulfan", "malathion", "profenofos", "acephate", "thiamethoxam",
    "lambda-cyhalothrin", "paraquat", "atrazine", "dimethoate", "quinalphos", "fipronil",
    "roundup", "confidor", "dithane", "regent", "bordeaux mixture", "copper oxychloride",
]
# Future-looking wording that must not appear in output.
FORECAST_TERMS = ["tomorrow", "next week", "expected to", "forecast", "will rain", "going to rain"]

# ----------------------------- Prompts -----------------------------
SUMMARY_PROMPT = """You are a weather data analyst writing for farmers.
The input is JSON with a location, a date range and the weekly summary rows of HISTORICAL daily weather data. Weeks start on Monday.
Write a plain-text summary of 5 to 7 sentences.
Rules:
- Use only the numbers and weeks given in the input. Do not calculate new totals or counts.
- A null value means the reading was missing. Say it was missing, never guess it.
- Mention the heavy-rain days and heat days counts if they are above zero.
- This is past data only. Do not forecast or predict. Never use words like "tomorrow", "next week" or "expected to".
- Do not mention any week or date that is not listed in the input.
- No markdown, no bullet points, no headings."""

ADVISORY_PROMPT = """You are an agronomy assistant.
The input is JSON with a location, a date range and a list "rows" of HISTORICAL daily weather readings with keys date, temp_max_c, rain_mm, humidity_pct, wind_kmph, heavy_rain, heat. A null value means the reading was missing.
For EACH row write a short, practical day-wise advisory suited to that day's recorded conditions, using only that row's values.
Return STRICT raw JSON only: a list of objects with exactly these keys: "date" (YYYY-MM-DD, copied exactly from the input), "irrigation", "spraying", "outdoor_work". No markdown, no code fences, no extra text.
Rules:
- One object per input row, in the same order. Do not mention any date that is not listed in the input.
- If heavy_rain is true, the text must mention "heavy rain". If heat is true, the text must mention "heat".
- Spraying advice must be generic (for example whether wind and rain conditions suit spraying). Never name any chemical, pesticide, fungicide or brand.
- This is past data only. Do not forecast or predict. Never use "tomorrow", "next week", "expected to" or similar future wording.
- If a value is null, say the reading is missing and give cautious general advice.
- Each text value is one or two short sentences."""

TRANSLATE_PROMPT = """Translate the advisory text into {language}.
The input is a JSON list of objects with keys "date", "irrigation", "spraying", "outdoor_work".
Return STRICT raw JSON only, with exactly the same structure: same number of objects, same order, same keys. No markdown, no code fences, no extra text.
Rules:
- Translate only the values of "irrigation", "spraying" and "outdoor_work".
- Keep every key and every "date" value (YYYY-MM-DD) exactly unchanged. Keep numbers as digits.
- Do not add, remove or reword the meaning of any advice. Do not add forecasts or any new information."""

# ----------------------------- Helpers -----------------------------
def get_api_key():
    key = None
    try:
        key = st.secrets.get("GROQ_API_KEY")  # raises if no secrets file exists
    except Exception:
        key = None
    return key or os.getenv("GROQ_API_KEY")


def call_groq(prompt, payload):
    """Single place for every Groq call. Returns text or None (after showing a message)."""
    try:
        client = Groq(api_key=API_KEY)
        resp = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": json.dumps(payload, default=str)},
            ],
            temperature=0.2,
            max_completion_tokens=4096,
        )
        text = (resp.choices[0].message.content or "").strip()
        if not text:
            st.warning("The AI returned an empty response. Please try again.")
            return None
        return text
    except Exception as e:
        st.error(f"Groq API error: {e}")
        return None


def to_records(df):
    """DataFrame -> list of dicts with ISO dates and None for missing values."""
    out = df.copy()
    for c in out.columns:
        if pd.api.types.is_datetime64_any_dtype(out[c]):
            out[c] = out[c].dt.strftime("%Y-%m-%d")
    out = out.astype(object).where(out.notna(), None)
    return out.to_dict(orient="records")


def show_missing(df):
    """Display copy where NaN shows as 'missing'."""
    out = df.copy()
    for c in out.columns:
        if pd.api.types.is_datetime64_any_dtype(out[c]):
            out[c] = out[c].dt.strftime("%Y-%m-%d")
    return out.astype(object).where(out.notna(), "missing").astype(str)


def parse_json_list(text):
    """Strip code fences and parse a JSON list safely. Returns list or None."""
    t = text.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else ""
        t = t.rstrip()
        if t.endswith("```"):
            t = t[:-3]
    s, e = t.find("["), t.rfind("]")
    if s == -1 or e == -1 or e < s:
        return None
    try:
        parsed = json.loads(t[s:e + 1])
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, list) else None


def check_text(text, forecast=True):
    """Warn about blocked chemical names and (optionally) forecast wording."""
    low = text.lower()
    hits = [t for t in BLOCKED_TERMS if t in low]
    if hits:
        st.warning(f"Output mentions possible chemical/brand names ({', '.join(hits)}). Remove them; advice must be generic.")
    if forecast:
        fhits = [t for t in FORECAST_TERMS if t in low]
        if fhits:
            st.warning(f"Output contains forecast-style wording ({', '.join(fhits)}). This app is historical only; review it.")


def validate_advisory(items, allowed_dates):
    """Keep only rows whose date was sent. Returns (valid, rejected_dates, incomplete_dates)."""
    valid, rejected, incomplete, seen = [], [], [], set()
    for it in items:
        if not isinstance(it, dict):
            rejected.append("(not an object)")
            continue
        d = str(it.get("date", "")).strip()[:10]
        if d not in allowed_dates:
            rejected.append(d or "(blank date)")
            continue
        if d in seen:
            continue
        if not all(k in it for k in TEXT_KEYS):
            incomplete.append(d)
            continue
        seen.add(d)
        valid.append({"date": d, **{k: str(it[k]).strip() for k in TEXT_KEYS}})
    return valid, rejected, incomplete


def flags_text(heavy, heat):
    f = (["heavy rain"] if heavy else []) + (["heat"] if heat else [])
    return ", ".join(f) if f else "none"


# ----------------------------- Page header -----------------------------
st.set_page_config(page_title="Weather Report & Farm Advisory", layout="wide")
st.title("Weather Report & Farm Advisory")
st.warning("Historical data analysis only. This is not an official forecast.")

API_KEY = get_api_key()
if not API_KEY:
    st.error("GROQ_API_KEY not found. Add it to .streamlit/secrets.toml or a .env file and restart the app.")
    st.stop()

# ----------------------------- Load data -----------------------------
st.header("1. Data")
use_sample = st.checkbox("Use sample data", help=f"Loads {SAMPLE_PATH}")
uploaded = st.file_uploader("Upload weather_daily.csv", type=["csv"])

if use_sample:
    if not os.path.exists(SAMPLE_PATH):
        st.error(f"{SAMPLE_PATH} not found. Run `python generate_data.py` first.")
        st.stop()
    source = SAMPLE_PATH
elif uploaded is not None:
    uploaded.seek(0)
    source = uploaded
else:
    st.info("Upload a CSV or tick 'Use sample data' to begin.")
    st.stop()

try:
    raw = pd.read_csv(source)
except pd.errors.EmptyDataError:
    st.error("The file is empty.")
    st.stop()
except Exception as e:
    st.error(f"Could not read the file: {e}")
    st.stop()

if raw.empty:
    st.error("The file has no data rows.")
    st.stop()

raw.columns = [str(c).strip() for c in raw.columns]
missing_cols = [c for c in REQUIRED_COLS if c not in raw.columns]
if missing_cols:
    st.error(f"Missing required column(s): {', '.join(missing_cols)}. Expected: {', '.join(REQUIRED_COLS)}")
    st.stop()

st.caption("Preview (first 20 rows of the file)")
st.dataframe(show_missing(raw.head(20)))

# ----------------------------- Clean -----------------------------
df = raw[REQUIRED_COLS].copy()
df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.normalize()
df["location"] = df["location"].astype("string").str.strip()
bad_cells = 0
for c in NUM_COLS:
    coerced = pd.to_numeric(df[c], errors="coerce")
    bad_cells += int((coerced.isna() & df[c].notna()).sum())
    df[c] = coerced

bad_rows = df["date"].isna() | df["location"].isna() | (df["location"] == "")
if bad_rows.sum() > 0:
    st.warning(f"{int(bad_rows.sum())} row(s) had an unparseable date or blank location and were dropped.")
df = df[~bad_rows].copy()
if bad_cells > 0:
    st.warning(f"{bad_cells} non-numeric value(s) were treated as missing (not filled in).")
if df.empty:
    st.error("No usable rows remain after cleaning.")
    st.stop()

df["location"] = df["location"].astype(str)
dups = df.duplicated(["location", "date"], keep="first")
if dups.sum() > 0:
    st.warning(f"{int(dups.sum())} duplicate location/date row(s) dropped (first kept).")
df = df[~dups].copy()

# Flags computed in pandas (NaN compares False)
df["heavy_rain"] = df["rain_mm"] > HEAVY_RAIN_MM
df["heat"] = df["temp_max_c"] > HEAT_C
df["has_reading"] = df[NUM_COLS].notna().any(axis=1)

# ----------------------------- Controls -----------------------------
st.sidebar.header("Controls")
loc = st.sidebar.selectbox("Location", sorted(df["location"].unique()))
loc_df = df[df["location"] == loc]
dmin, dmax = loc_df["date"].min().date(), loc_df["date"].max().date()
picked = st.sidebar.date_input(
    "Date range", value=(dmin, dmax), min_value=dmin, max_value=dmax, key=f"range_{loc}"
)
if not (isinstance(picked, (tuple, list)) and len(picked) == 2):
    st.info("Pick both a start date and an end date in the sidebar.")
    st.stop()
start, end = pd.Timestamp(picked[0]), pd.Timestamp(picked[1])

data = loc_df[(loc_df["date"] >= start) & (loc_df["date"] <= end)].sort_values("date").reset_index(drop=True)
if data.empty:
    st.warning("No rows for this location and date range.")
    st.stop()

ctx = f"{loc}|{start:%Y-%m-%d}|{end:%Y-%m-%d}"

# ----------------------------- Metrics -----------------------------
full_range = pd.date_range(start, end, freq="D")
total_days = len(full_range)
reading_dates = set(data.loc[data["has_reading"], "date"])
days_with_readings = len(reading_dates)
heavy_days = int(data["heavy_rain"].sum())
heat_days = int(data["heat"].sum())

st.header(f"Report: {loc}, {start:%Y-%m-%d} to {end:%Y-%m-%d}")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Total days in range", total_days)
m2.metric("Days with readings", days_with_readings)
m3.metric(f"Heavy-rain days (> {HEAVY_RAIN_MM} mm)", heavy_days)
m4.metric(f"Heat days (> {HEAT_C} C)", heat_days)

# Missing dates (never filled in)
missing_dates = [d for d in full_range if d not in reading_dates]
if missing_dates:
    shown = ", ".join(d.strftime("%Y-%m-%d") for d in missing_dates[:40])
    more = f" ... and {len(missing_dates) - 40} more" if len(missing_dates) > 40 else ""
    st.warning(f"{len(missing_dates)} date(s) have no reading: {shown}{more}")

# Extreme values: warn but keep processing
extreme = data[(data["rain_mm"] > 200) | (data["temp_max_c"] > 50)]
if not extreme.empty:
    lines = [f"{r.date:%Y-%m-%d} (rain_mm={r.rain_mm}, temp_max_c={r.temp_max_c})" for r in extreme.itertuples()]
    st.warning("Possible data error, please verify: " + "; ".join(lines))

# ----------------------------- Weekly summary -----------------------------
w = data.copy()
w["week_start"] = w["date"] - pd.to_timedelta(w["date"].dt.weekday, unit="D")  # Monday
weekly = w.groupby("week_start").agg(
    readings=("has_reading", "sum"),
    avg_temp_max_c=("temp_max_c", "mean"),
    avg_temp_min_c=("temp_min_c", "mean"),
    total_rain_mm=("rain_mm", lambda s: s.sum(min_count=1)),
    avg_humidity_pct=("humidity_pct", "mean"),
    max_wind_kmph=("wind_kmph", "max"),
    heavy_rain_days=("heavy_rain", "sum"),
    heat_days=("heat", "sum"),
).reset_index()
weekly["week_start"] = weekly["week_start"].dt.strftime("%Y-%m-%d")
weekly = weekly.round(1)

st.subheader("Weekly summary (weeks start Monday)")
st.dataframe(show_missing(weekly))
st.caption("Missing readings are shown as 'missing' and excluded from averages.")

# ----------------------------- Charts -----------------------------
st.subheader("Charts")
cd = data.set_index("date").reindex(full_range)
cd.index.name = "date"
is_heat = cd["heat"].eq(True)
is_heavy = cd["heavy_rain"].eq(True)
cd["heat_day_temp"] = cd["temp_max_c"].where(is_heat)

t_cols, t_colors = ["temp_max_c", "temp_min_c"], ["#e67e22", "#3498db"]
if cd["heat_day_temp"].notna().any():
    t_cols.append("heat_day_temp")
    t_colors.append("#d62728")
st.caption("Temperature (C). Heat days are drawn in red.")
st.line_chart(cd[t_cols].astype(float), color=t_colors)
if cd["heat_day_temp"].notna().any():
    st.caption("Heat days as points (single days do not show on a line)")
    st.scatter_chart(
        cd[["temp_max_c", "heat_day_temp"]].astype(float).reset_index(),
        x="date", y=["temp_max_c", "heat_day_temp"], color=["#e67e22", "#d62728"],
    )

rain_df = pd.DataFrame({
    "rain_mm": cd["rain_mm"].where(~is_heavy),
    "heavy_rain_mm": cd["rain_mm"].where(is_heavy),
}).astype(float)
r_cols, r_colors = ["rain_mm"], ["#3498db"]
if rain_df["heavy_rain_mm"].notna().any():
    r_cols.append("heavy_rain_mm")
    r_colors.append("#d62728")
st.caption("Rainfall (mm). Heavy-rain days are drawn in red. Very large values can squash the other bars.")
st.bar_chart(rain_df[r_cols], color=r_colors)

st.subheader("Flagged days")
flagged = data[data["heavy_rain"] | data["heat"]][["date", "location", "temp_max_c", "rain_mm", "heavy_rain", "heat"]]
if flagged.empty:
    st.info("No heavy-rain or heat days in this range.")
else:
    st.dataframe(show_missing(flagged))

# ----------------------------- AI features -----------------------------
st.header("2. AI text features")

# a) Weekly summary
st.subheader("a) Weekly weather summary")
if st.button("Generate weekly summary"):
    payload = {"location": loc, "start": f"{start:%Y-%m-%d}", "end": f"{end:%Y-%m-%d}",
               "weekly_summary": to_records(weekly)}
    text = call_groq(SUMMARY_PROMPT, payload)
    if text:
        check_text(text)
        st.session_state["summary"] = {"key": ctx, "text": text}

summ = st.session_state.get("summary")
summ_text = summ["text"] if summ and summ["key"] == ctx else ""
if summ_text:
    st.write(summ_text)

report_lines = [
    f"Weather summary - {loc}",
    f"Period: {start:%Y-%m-%d} to {end:%Y-%m-%d}",
    "Historical data analysis only. Not an official forecast.",
    f"Generated: {datetime.now():%Y-%m-%d %H:%M}",
    "", "Weekly table (computed with pandas):", show_missing(weekly).to_string(index=False),
]
if summ_text:
    report_lines += ["", "AI summary:", summ_text]
st.download_button("Download weekly summary (txt)", "\n".join(report_lines),
                   file_name="weekly_summary.txt", mime="text/plain")

# b) Day-wise advisories
st.subheader("b) Day-wise advisories")
max_n = min(MAX_ADVISORY_DAYS, len(data))
n_days = int(st.number_input(
    f"Number of days to send to the AI (max {MAX_ADVISORY_DAYS}, taken from the start of the range)",
    min_value=1, max_value=max_n, value=max_n, step=1))
if len(data) > n_days:
    st.info(f"Only the first {n_days} day(s) are used: {data['date'].iloc[0]:%Y-%m-%d} to "
            f"{data['date'].iloc[n_days - 1]:%Y-%m-%d}.")
adv_in = data.head(n_days)[ADV_COLS]
adv_key = f"{ctx}|{n_days}"
flag_map = {r.date.strftime("%Y-%m-%d"): (bool(r.heavy_rain), bool(r.heat)) for r in adv_in.itertuples()}

if st.button("Generate advisories"):
    payload = {"location": loc, "start": f"{start:%Y-%m-%d}", "end": f"{end:%Y-%m-%d}",
               "rows": to_records(adv_in)}
    text = call_groq(ADVISORY_PROMPT, payload)
    if text:
        st.session_state.pop("translation", None)
        items = parse_json_list(text)
        if items is None:
            st.error("The AI output was not valid JSON. Please try again.")
        else:
            valid, rejected, incomplete = validate_advisory(items, set(flag_map))
            if rejected:
                st.warning(f"Rejected advisory date(s) not in the selected data: {', '.join(rejected)}")
            if incomplete:
                st.warning(f"Rows missing required keys were dropped: {', '.join(incomplete)}")
            if not valid:
                st.error("No valid advisory rows were returned. Please try again.")
            else:
                got = {r["date"] for r in valid}
                not_covered = [d for d in flag_map if d not in got]
                if not_covered:
                    st.warning(f"No advisory returned for: {', '.join(not_covered)}")
                # flagged days must mention their flag
                weak = []
                for r in valid:
                    heavy, heat = flag_map[r["date"]]
                    blob = " ".join(r[k] for k in TEXT_KEYS).lower()
                    if (heavy and "heavy rain" not in blob and "heavy-rain" not in blob) or (heat and "heat" not in blob):
                        weak.append(r["date"])
                if weak:
                    st.warning(f"Advisory does not mention the heavy-rain/heat flag on: {', '.join(weak)}")
                check_text(" ".join(" ".join(r[k] for k in TEXT_KEYS) for r in valid))
                adv_df = pd.DataFrame([
                    {"date": r["date"], "flags": flags_text(*flag_map[r["date"]]),
                     **{k: r[k] for k in TEXT_KEYS}} for r in valid
                ])
                st.session_state["advisory"] = {"key": adv_key, "rows": valid, "df": adv_df}

adv = st.session_state.get("advisory")
if adv and adv["key"] == adv_key:
    st.dataframe(adv["df"])
    st.download_button("Download advisory (CSV)", adv["df"].to_csv(index=False).encode("utf-8"),
                       file_name="advisory_english.csv", mime="text/csv")

# c) Translation
st.subheader("c) Regional-language translation")
lang = st.selectbox("Language", LANGUAGES, index=0)
if st.button("Translate advisory"):
    if not (adv and adv["key"] == adv_key):
        st.warning("Generate the advisory for this selection first.")
    else:
        text = call_groq(TRANSLATE_PROMPT.replace("{language}", lang), adv["rows"])
        if text:
            items = parse_json_list(text)
            ok = items is not None and all(
                isinstance(i, dict) and all(k in i for k in ["date"] + TEXT_KEYS) for i in items)
            en_dates = sorted(r["date"] for r in adv["rows"])
            if not ok or sorted(str(i["date"]).strip() for i in items) != en_dates:
                st.warning("Translation rejected: the dates do not match the English advisory (or the JSON was invalid).")
                st.session_state.pop("translation", None)
            else:
                tr_rows = [{"date": str(i["date"]).strip(), **{k: str(i[k]).strip() for k in TEXT_KEYS}} for i in items]
                check_text(" ".join(" ".join(r[k] for k in TEXT_KEYS) for r in tr_rows), forecast=False)
                st.session_state["translation"] = {"key": adv_key, "lang": lang, "rows": tr_rows,
                                                   "df": pd.DataFrame(tr_rows)}

tr = st.session_state.get("translation")
if adv and adv["key"] == adv_key and tr and tr["key"] == adv_key:
    left, right = st.columns(2)
    left.markdown("**English**")
    left.dataframe(adv["df"][["date"] + TEXT_KEYS])
    right.markdown(f"**{tr['lang']}**")
    right.dataframe(tr["df"])
    tr_txt = "\n\n".join(
        f"{r['date']}\nirrigation: {r['irrigation']}\nspraying: {r['spraying']}\noutdoor_work: {r['outdoor_work']}"
        for r in tr["rows"])
    st.download_button("Download translation (txt)", tr_txt.encode("utf-8"),
                       file_name=f"advisory_{tr['lang'].lower()}.txt", mime="text/plain")

# ----------------------------- Footer -----------------------------
st.divider()
st.caption(
    "Responsible AI note: Historical data only, not an official forecast. Flags and numbers are computed with "
    "pandas; AI writes text only and may be wrong. No specific chemicals are recommended. Review all AI output "
    "before use. Use synthetic or non-personal data only."
)
