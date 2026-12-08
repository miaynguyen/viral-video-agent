import sys
import joblib
import pandas as pd

import pipeline_video  # noqa: F401  needed so the saved pipeline can be loaded
import virality

# ---------------------------------------------------------
# Load the videos and score them with the Engineered Virality skill
# ---------------------------------------------------------

file_name = sys.argv[1] if len(sys.argv) > 1 else "new_videos.csv"
# the spreadsheet to score: give its name after the command
# (python predict.py my_videos.xlsx), or it uses new_videos.csv

raw = virality.load(file_name)
mapping = virality.map_columns(raw)
# CSV, TSV, XLSX or JSON; column names are matched loosely by the skill's scorer.
# Framework metrics: skip rate (or views past 3s / thumbstop), retention at 5s,
# shares or share rate, average watch time, length. The wellness export has no
# skip rate or 5s retention, so those show as missing until an export includes them.

rows = sorted(virality.score(raw, mapping), key=lambda r: r["row"])
videos = pd.DataFrame(rows)
# one record per video, back in file order: every metric as a rate, a pass / near / miss
# check per target, the distribution stage, and the primary fix in the skill's gate order
# (skip rate, then 5s retention, then share rate, then average watch time)

for metric in virality.TARGETS:
    videos[metric + "_check"] = [
        "missing" if c is None else "near" if c == "near" else "hit" if c else "miss"
        for c in (r["checks"][metric] for r in rows)
    ]
videos["missing"] = [
    ", ".join(virality.METRIC_LABELS[m] for m in virality.TARGETS if r["checks"][m] is None)
    for r in rows
]
videos = videos.drop(columns=["checks"])

# ---------------------------------------------------------
# Baseline: the model trained on the wellness account
# ---------------------------------------------------------

saved = joblib.load("viral_model.joblib")
preprocessing, model, features = saved["preprocessing"], saved["model"], saved["features"]
# saved by save_model.py: the fitted pipeline, the logistic regression and its 3 features
# (average watch time, share of the video watched, share rate)

model_input = pd.DataFrame({
    "views": videos["views"],
    "avg_watch": videos["avg_watch_time"],
    "length": videos["length"],
    "likes": videos["like_rate"] / 100 * videos["views"],
    "shares": videos["share_rate"] / 100 * videos["views"],
    "post_day": pd.to_datetime(videos["date"] if "date" in videos else pd.Series(index=videos.index, dtype=object),
                               errors="coerce").dt.day_name(),
})
# rebuild the columns the pipeline was trained on from the scorer's rates,
# so exports that give rates instead of counts still work

scoreable = model_input[["views", "avg_watch", "length", "shares"]].notna().all(axis=1)
videos["viral_chance"] = float("nan")
if scoreable.any():
    X = pd.DataFrame(preprocessing.transform(model_input[scoreable]),
                     columns=preprocessing.get_feature_names_out())[features].values
    videos.loc[scoreable, "viral_chance"] = model.predict_proba(X)[:, 1]
videos["prediction"] = videos["viral_chance"].map(
    lambda p: "Not scored" if pd.isna(p) else "Likely viral" if p >= 0.5 else "Likely not viral")
# chance of passing 100k views by the wellness account's standard; videos without
# views, watch time, length and shares can't be scored by the model

# ---------------------------------------------------------
# Report
# ---------------------------------------------------------

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

def show(metric, row):
    value = row[metric]
    if pd.isna(value):
        return "—"
    return f"{value:.1f} s" if metric == "avg_watch_time" else f"{value:.2f}%"

for i, row in videos.iterrows():
    posted = f" (posted {row['date']})" if pd.notna(row.get("date")) else ""
    views = f"{row['views']:,.0f} views" if pd.notna(row["views"]) else "views not given"
    print(f"\nVideo {i + 1}{posted}: {views} · stage: {row['stage']}")
    if pd.notna(row["viral_chance"]):
        print(f"  Baseline model (wellness account): {row['prediction']}, "
              f"{row['viral_chance']:.0%} chance of 100k+ views")
    for metric, label in virality.METRIC_LABELS.items():  # gate order
        op, target, _ = virality.TARGETS[metric]
        unit = "s" if metric == "avg_watch_time" else "%"
        print(f"  {label:<19}{show(metric, row):>9}   {'target ' + op + ' ' + format(target, 'g') + unit:<14}"
              f"{row[metric + '_check']}")
    if isinstance(row.get("watch_note"), str):
        print(f"  ({row['watch_note']})")
    print(f"  Primary fix: {row['primary_fix']}")

context_columns = [c for c in ["hook", "video_type", "song_or_topic", "goal", "topic"] if c in raw.columns]
for c in context_columns:
    videos["context_" + c] = raw[c].values
# optional description columns the team can fill in; the AI layer uses them to make the
# advice specific to the video (the scorer and the model don't use them)

columns = (["date", "post_id", "views", "viral_chance", "prediction", "stage"]
           + list(virality.TARGETS) + [m + "_check" for m in virality.TARGETS]
           + ["length", "watch_pct_of_length", "watch_note", "primary_gate", "primary_fix", "missing",
              "composite"] + ["context_" + c for c in context_columns])
videos.reindex(columns=columns).to_csv("predictions.csv", index=False)

ranked = sorted(rows, key=lambda r: r["composite"], reverse=True)
unmapped = [c for c in raw.columns if c not in mapping.values()]
with open("scorecard.md", "w", encoding="utf-8") as f:
    f.write(virality.report(ranked, mapping, unmapped))
print("\nSaved predictions.csv (one row per video) and scorecard.md (the skill's ranked scorecard)")
# the next step (agent.py) reads predictions.csv to write the advice
