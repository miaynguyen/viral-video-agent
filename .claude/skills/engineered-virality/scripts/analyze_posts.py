#!/usr/bin/env python3
"""Score short-form video posts against the Engineered Virality benchmarks.

Usage:
    python3 analyze_posts.py posts.csv [--out report.md] [--json scored.json]

Accepts CSV, TSV, XLSX or JSON. Column names are matched loosely (case, spaces,
punctuation ignored). Rates may be given as percents (32.5), fractions (0.325)
or derived from counts (shares / views).
"""
import argparse
import json
import re
import sys

import pandas as pd

TARGETS = {
    "skip_rate": ("<", 40.0, "Hook"),
    "share_rate": (">", 6.0, "Value of content"),
    "avg_watch_time": (">", 21.0, "Value / retention tactics / hook"),
    "retention_5s": (">=", 50.0, "Hook / retention tactics"),
}

ALIASES = {
    "post_id": ["postid", "id", "post", "title", "name", "url", "link", "videoid"],
    "date": ["date", "published", "posted", "postdate", "publishdate", "publishtime", "createtime", "postedat"],
    "platform": ["platform", "network", "channel"],
    "hook": ["hook", "hooktext", "openingline", "idea", "caption"],
    "topic": ["topic", "category", "niche", "tok", "theme"],
    "views": ["views", "plays", "videoviews", "totalplays", "impressions"],
    "reach": ["reach", "accountsreached", "viewers", "uniqueviewers"],
    "skip_rate": ["skiprate", "skip", "skippct"],
    "thumbstop": ["thumbstop", "thumbstoprate", "holdrate", "viewratepast3seconds", "past3s", "3sviewrate"],
    "views_3s": ["views3s", "3secondviews", "threesecondviews", "viewspast3s"],
    "avg_watch_time": ["averagewatchtime", "avgwatchtime", "avgwatch", "awt", "averageviewduration", "avgviewduration"],
    "length": ["length", "duration", "videolength", "videoduration", "runtime"],
    "retention_5s": ["retention5s", "retentionat5s", "ret5s", "5sretention"],
    "completion_rate": ["completionrate", "watchedfullvideo", "fullwatchrate", "completion"],
    "shares": ["shares", "sends", "share"],
    "share_rate": ["sharerate", "sendrate"],
    "saves": ["saves", "save", "bookmarks", "favorites"],
    "save_rate": ["saverate"],
    "likes": ["likes", "like", "hearts"],
    "like_rate": ["likerate"],
    "comments": ["comments", "comment"],
    "comment_rate": ["commentrate"],
    "follows": ["follows", "newfollowers", "followsgained", "followers gained"],
    "nonfollower_pct": ["nonfollowers", "nonfollowerpct", "nonfollowerspct", "pctnonfollowers"],
    "foryou_pct": ["foryou", "fyp", "foryoupct", "foryoupage", "explore", "reelstab"],
    "search_pct": ["search", "searchpct", "searchtraffic"],
}


def norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def load(path):
    p = path.lower()
    if p.endswith((".xlsx", ".xls")):
        return pd.read_excel(path)
    if p.endswith(".json"):
        return pd.read_json(path)
    if p.endswith(".tsv"):
        return pd.read_csv(path, sep="\t")
    return pd.read_csv(path)


def map_columns(df):
    mapping = {}
    cols = {norm(c): c for c in df.columns}
    for field, names in ALIASES.items():
        cands = [norm(field)] + [norm(n) for n in names]
        for c in cands:
            if c in cols and cols[c] not in mapping.values():
                mapping[field] = cols[c]
                break
    return mapping


def num(v):
    """Parse numbers like '3,048,800', '32.5%', '19.9s', '1.2K', '0:57'."""
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().lower().replace(",", "")
    if not s:
        return None
    m = re.fullmatch(r"(\d+):(\d{1,2})", s)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))
    mult = 1
    if s.endswith("k"):
        mult, s = 1e3, s[:-1]
    elif s.endswith("m") and not s.endswith("ms"):
        mult, s = 1e6, s[:-1]
    s = s.rstrip("%s").strip()
    try:
        return float(s) * mult
    except ValueError:
        return None


def as_pct(v):
    if v is None:
        return None
    return v * 100 if 0 <= v <= 1 else v


def rate(row, rate_key, count_key, denom):
    r = as_pct(row.get(rate_key))
    if r is not None:
        return r
    c = row.get(count_key)
    if c is not None and denom:
        return c / denom * 100
    return None


def stage(views, nonfollower):
    """Rough distribution-ring estimate. Thresholds beyond ~300 are heuristics."""
    if views is None:
        return "unknown"
    if views < 500 and (nonfollower is None or nonfollower < 50):
        return "Test audience (stalled)"
    if views < 10_000:
        return "Micro Tok"
    if views < 100_000:
        return "Macro Tok"
    return "The masses"


def check(metric, value):
    if value is None:
        return None
    op, tgt, _ = TARGETS[metric]
    ok = {"<": value < tgt, ">": value > tgt, ">=": value >= tgt}[op]
    if not ok and abs(value - tgt) <= tgt * 0.025:
        return "near"
    return ok


def score(df, mapping):
    out = []
    for i, raw in df.iterrows():
        r = {}
        for field, col in mapping.items():
            if field in ("post_id", "date", "platform", "hook", "topic"):
                r[field] = None if pd.isna(raw[col]) else str(raw[col])
            else:
                r[field] = num(raw[col])
        views = r.get("views")
        rec = {k: r.get(k) for k in ("post_id", "date", "platform", "hook", "topic")}
        rec["post_id"] = rec["post_id"] or f"row {i + 2}"
        rec["row"] = i  # position in the input file; the output below is sorted by rank
        rec["views"] = views

        skip = as_pct(r.get("skip_rate"))
        if skip is None and r.get("thumbstop") is not None:
            skip = 100 - as_pct(r["thumbstop"])
        if skip is None and r.get("views_3s") is not None and views:
            skip = 100 - r["views_3s"] / views * 100
        rec["skip_rate"] = skip
        rec["share_rate"] = rate(r, "share_rate", "shares", views)
        rec["save_rate"] = rate(r, "save_rate", "saves", views)
        rec["like_rate"] = rate(r, "like_rate", "likes", views)
        rec["comment_rate"] = rate(r, "comment_rate", "comments", views)
        rec["avg_watch_time"] = r.get("avg_watch_time")
        rec["length"] = r.get("length")
        rec["retention_5s"] = as_pct(r.get("retention_5s"))
        rec["completion_rate"] = as_pct(r.get("completion_rate"))
        rec["nonfollower_pct"] = as_pct(r.get("nonfollower_pct"))
        rec["foryou_pct"] = as_pct(r.get("foryou_pct"))
        rec["search_pct"] = as_pct(r.get("search_pct"))
        rec["follows"] = r.get("follows")
        if rec["avg_watch_time"] and rec["length"]:
            rec["watch_pct_of_length"] = rec["avg_watch_time"] / rec["length"] * 100

        checks = {m: check(m, rec.get(m)) for m in TARGETS}
        # Short videos can't hit 21s; judge them on % watched instead.
        if rec["length"] and rec["length"] < 21 and rec.get("watch_pct_of_length") is not None:
            checks["avg_watch_time"] = rec["watch_pct_of_length"] >= 70
            rec["watch_note"] = "video < 21s: judged on % of length watched (>=70%)"
        rec["checks"] = checks
        known = [v for v in checks.values() if v is not None]
        rec["passes"] = sum(v is True for v in known)
        rec["scored"] = len(known)

        # Weakest lever, in gate order: hook first, then value, then retention.
        # primary_gate is the same decision as a stable code, for scripts that build on this one.
        if checks["skip_rate"] is False:
            rec["primary_gate"] = "skip_rate"
            rec["primary_fix"] = "Hook (skip rate above 40%)"
        elif checks["retention_5s"] is False:
            rec["primary_gate"] = "retention_5s"
            rec["primary_fix"] = "Hook / first 5s (under 50% still watching at 5s)"
        elif checks["share_rate"] is False:
            rec["primary_gate"] = "share_rate"
            rec["primary_fix"] = "Value of content (share rate under 6%)"
        elif checks["avg_watch_time"] is False:
            rec["primary_gate"] = "avg_watch_time"
            rec["primary_fix"] = "Retention tactics — open loops, pacing (watch time low)"
        elif rec["scored"] == 0:
            rec["primary_gate"] = "no_data"
            rec["primary_fix"] = "Not enough data"
        elif "near" in checks.values():
            near = [m for m, v in checks.items() if v == "near"]
            rec["primary_gate"] = "on_target"
            rec["primary_fix"] = "Borderline on " + ", ".join(near) + " — otherwise on target"
        else:
            rec["primary_gate"] = "on_target"
            rec["primary_fix"] = "Clears available targets — repeat the format (simulate it)"
        rec["stage"] = stage(views, rec["nonfollower_pct"])
        out.append(rec)

    # Composite rank: gate metrics weighted toward skip and share.
    def comp(x):
        s = 0
        if x["skip_rate"] is not None:
            s += (40 - x["skip_rate"]) * 2
        if x["share_rate"] is not None:
            s += (x["share_rate"] - 6) * 4
        if x["avg_watch_time"] is not None:
            s += (x["avg_watch_time"] - 21) * 0.5
        if x["retention_5s"] is not None:
            s += (x["retention_5s"] - 50) * 0.5
        return s

    for x in out:
        x["composite"] = round(comp(x), 1)
    return sorted(out, key=lambda x: x["composite"], reverse=True)


def fmt(v, unit=""):
    if v is None:
        return "—"
    if unit == "%":
        return f"{v:.2f}%"
    if unit == "s":
        return f"{v:.1f}s"
    return f"{v:,.0f}"


def mark(ok):
    if ok is None:
        return ""
    if ok == "near":
        return " ~"
    return " ✓" if ok else " ✗"


def report(rows, mapping, unmapped):
    L = ["# Engineered Virality scorecard", ""]
    L.append("Targets: skip < 40% · share > 6% · avg watch > 21s · 50% retained at 5s  (✓ hit · ~ within 2.5% · ✗ miss)")
    L.append("")
    L.append("| Rank | Post | Views | Skip | Share | Avg watch | Ret 5s | Stage | Primary fix |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for n, x in enumerate(rows, 1):
        c = x["checks"]
        L.append(
            f"| {n} | {x['post_id'][:40]} | {fmt(x['views'])} | {fmt(x['skip_rate'], '%')}{mark(c['skip_rate'])} "
            f"| {fmt(x['share_rate'], '%')}{mark(c['share_rate'])} | {fmt(x['avg_watch_time'], 's')}{mark(c['avg_watch_time'])} "
            f"| {fmt(x['retention_5s'], '%')}{mark(c['retention_5s'])} | {x['stage']} | {x['primary_fix']} |"
        )
    L.append("")
    # Pattern summary
    n = len(rows)
    for m, label in [("skip_rate", "skip rate"), ("share_rate", "share rate"),
                     ("avg_watch_time", "avg watch time"), ("retention_5s", "5s retention")]:
        vals = [x["checks"][m] for x in rows if x["checks"][m] is not None]
        if vals:
            near = sum(v == "near" for v in vals)
            extra = f" ({near} borderline)" if near else ""
            L.append(f"- {label}: {sum(v is True for v in vals)}/{len(vals)} posts hit target{extra}")
    fixes = pd.Series([x["primary_fix"] for x in rows]).value_counts()
    L.append("")
    L.append("Most common primary fix:")
    for k, v in fixes.items():
        L.append(f"- {k}: {v} of {n}")
    with_views = [x for x in rows if x["views"] is not None and x["skip_rate"] is not None]
    if len(with_views) >= 4:
        s = pd.DataFrame(with_views)
        corr = s[["views", "skip_rate", "share_rate", "avg_watch_time"]].apply(pd.to_numeric, errors="coerce").corr(method="spearman")["views"]
        L.append("")
        L.append("Rank correlation with views (Spearman, small samples are noisy):")
        for k in ("skip_rate", "share_rate", "avg_watch_time"):
            if pd.notna(corr.get(k)):
                L.append(f"- {k}: {corr[k]:+.2f}")
    L.append("")
    L.append("Column mapping used: " + ", ".join(f"{k}←'{v}'" for k, v in mapping.items()))
    if unmapped:
        L.append("Unmapped columns: " + ", ".join(map(str, unmapped)))
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--out")
    ap.add_argument("--json")
    a = ap.parse_args()
    df = load(a.path)
    mapping = map_columns(df)
    if not mapping:
        sys.exit("No recognizable columns. Rename to e.g. views, skip_rate, shares, avg_watch_time.")
    unmapped = [c for c in df.columns if c not in mapping.values()]
    rows = score(df, mapping)
    md = report(rows, mapping, unmapped)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # the ✓/✗ marks fail on Windows' default console encoding
    print(md)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(md)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(rows, f, indent=2, default=str)


if __name__ == "__main__":
    main()
