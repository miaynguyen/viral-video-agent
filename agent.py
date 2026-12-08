import os
import re
import pandas as pd

import virality

# ---------------------------------------------------------
# The AI layer: turns the scorecard + the skill + the playbook into advice
# ---------------------------------------------------------
# Run predict.py first: it creates predictions.csv.
# Then run: python agent.py
#
# Two modes:
#   - API mode (automatic): if Claude API credentials are available (ANTHROPIC_API_KEY,
#     or an `ant auth login` profile), the script asks Claude for advice on each video
#     and saves it to advice.md
#   - Manual mode: with RUN_MODE=manual, or if the anthropic package isn't installed,
#     the script writes prompt_for_claude.md, which you paste into Claude (claude.ai) yourself

MODEL = "claude-haiku-5-5"
# a small, fast, low-cost Claude model; enough for short written advice

skill, framework = virality.skill_text()
playbook = open("playbook.md", encoding="utf-8").read()
predictions = pd.read_csv("predictions.csv")
# the Engineered Virality skill and its framework notes, the researched tactics,
# and the scorer's output from predict.py

instructions = f"""You are the Engineered Virality coach for a short-form video team.
Follow the skill, the framework notes and the playbook below.

The scorer and a baseline model have already run. For each video you get its scorecard
against the framework's targets, its primary fix (chosen in the skill's gate order: skip rate,
then 5s retention, then share rate, then average watch time), its distribution stage, and
any description the team wrote. Your job is to explain that result and say what to change
on the next, similar video.

Write exactly these parts, in this order, in plain language:
**Verdict:** one sentence naming the gate the video failed (or that it cleared the targets)
and the lever to pull.
Then the fixes as a numbered list, each line starting with a bold title, like
"1. **Open on the payoff.** ...". Give exactly the number of fixes the video asks for, all
for the primary fix's lever, taken from that lever's section of the playbook. If the video
gives a hook, type, song/topic or goal, apply each fix to it: refer to the actual hook and
suggest a concrete rewrite or edit where it helps.
**Next hooks:** then exactly 3 lines, each starting with "- " and holding one new hook in
quotes, written for the same lever. If the video has a hook, simulate it: keep what works
in its structure and change the meat.
**Missing data:** one sentence naming the metrics marked missing and what each would show.
Leave this part out if nothing is missing.

Rules:
- Keep the scorecard's numbers as given. Don't recompute them, and don't add numbers that
  aren't in the video's details.
- Use only the details given. Never invent facts about the video, the creator or the song.
- "Song or topic" can name a section of a song (chorus, verse, bridge). A section is not
  the song's title; never call it a title.
- Never suggest a "watch until the end" prompt: the playbook lists it as engagement bait.
- Keep the whole response under 200 words.

SKILL:
{skill}

FRAMEWORK NOTES:
{framework}

PLAYBOOK:
{playbook}"""
# the instructions Claude follows: the skill decides, Claude explains and writes

TARGETS_LINE = ("Targets: skip rate under 40% (left in the first 3 seconds) · 5s retention 50% or more · "
                "share rate over 6% · average watch time over 21 s (videos under 21 s: 70% of the length watched)")

LEVER_WORDS = {
    "skip_rate": ["hook", "skip"],
    "retention_5s": ["hook", "5s", "5 s", "five seconds", "first 5", "first five"],
    "share_rate": ["share", "value"],
    "avg_watch_time": ["watch", "retention", "loop", "pacing"],
    "on_target": ["target", "repeat", "simulat", "keep"],
    "no_data": ["data", "missing", "export"],
}
# words that show the verdict names the right gate or lever

MISSING_WORDS = {"Skip rate": "skip", "5s retention": "retention", "Share rate": "shar",
                 "Average watch time": "watch"}


def missing_metrics(row):
    return row["missing"] if isinstance(row["missing"], str) else ""
# an empty cell in predictions.csv reads back as NaN


def fixes_to_give(row):
    return 2 if row["primary_gate"] in virality.TARGETS else 1
# decided in code, not left to Claude: a video that misses a target gets 2 fixes for that
# lever; a video on target (or without enough data) gets 1


def scorecard(row):
    lines = []
    for metric, label in virality.METRIC_LABELS.items():
        op, target, _ = virality.TARGETS[metric]
        value = row[metric]
        unit = "s" if metric == "avg_watch_time" else "%"
        if pd.isna(value):
            shown = "missing"
        elif metric == "avg_watch_time":
            length = f" of a {row['length']:.0f} s video" if pd.notna(row["length"]) else ""
            shown = f"{value:.1f} s{length}"
        else:
            shown = f"{value:.2f}%"
        status = row[metric + "_check"]
        lines.append(f"- {label}: {shown} (target {op} {target:g}{unit})"
                     + ("" if status == "missing" else f": {status}"))
    if isinstance(row.get("watch_note"), str):
        lines.append(f"  ({row['watch_note']})")
    return "\n".join(lines)
# the scorecard as plain text: written by code, so its numbers can't drift


def describe_content(row):
    labels = {"context_hook": "Hook (first line said or shown)", "context_video_type": "Video type",
              "context_song_or_topic": "Song or topic", "context_topic": "Topic",
              "context_goal": "Goal of the post"}
    lines = [f"{label}: {row[col]}" for col, label in labels.items()
             if col in row and pd.notna(row[col]) and str(row[col]).strip()]
    return ("\nAbout the video:\n" + "\n".join(lines)) if lines else "\n(No description of the video was provided.)"
# the optional description columns the team filled in, if any


def describe(row, number):
    posted = f", posted {row['date']}" if pd.notna(row.get("date")) else ""
    views = f"{row['views']:,.0f} views" if pd.notna(row["views"]) else "views not given"
    baseline = ("" if pd.isna(row["viral_chance"]) else
                f"\nBaseline model (trained on the wellness account): {row['prediction']}, "
                f"{row['viral_chance']:.0%} chance of 100k+ views")
    missing = missing_metrics(row) or "none"
    return (f"Video {number}{posted} · {views} · stage: {row['stage']}"
            + baseline
            + f"\nScorecard:\n{scorecard(row)}\n{TARGETS_LINE}"
            + f"\nPrimary fix: {row['primary_fix']}"
            + f"\nMissing metrics: {missing}"
            + f"\nFixes to give: {fixes_to_give(row)}"
            + describe_content(row))
# one video's results, written out for Claude


def numbers_in(text):
    return [float(n) for n in re.findall(r"(\d+(?:\.\d+)?)\s*(?:%|s\b|sec\b|seconds\b)", text.replace(",", ""))]


def check_advice(advice, row, prompt):
    problems = []
    verdict = re.search(r"\*\*Verdict:\*\*(.*)", advice)
    if not verdict:
        problems.append("no verdict line")
    elif not any(w in verdict.group(1).lower() for w in LEVER_WORDS[row["primary_gate"]]):
        problems.append("verdict doesn't name the primary lever")
    fixes = len(re.findall(r"^\s*\d+[.)]\s+\*\*", advice, flags=re.MULTILINE))
    if fixes != fixes_to_give(row):
        problems.append(f"gave {fixes} fixes, expected {fixes_to_give(row)}")
    hooks_part = advice.split("**Next hooks:**", 1)
    hooks = len(re.findall(r"^\s*-\s+\S", re.split(r"\*\*Missing data:\*\*", hooks_part[1])[0],
                           flags=re.MULTILINE)) if len(hooks_part) == 2 else 0
    if hooks != 3:
        problems.append(f"gave {hooks} hooks, expected 3")
    missing = [m.strip() for m in missing_metrics(row).split(",") if m.strip()]
    if missing:
        part = advice.split("**Missing data:**", 1)
        if len(part) < 2:
            problems.append("doesn't say which metrics are missing")
        elif any(MISSING_WORDS[m] not in part[1].lower() for m in missing):
            problems.append("missing-data line skips a missing metric")
    if len(advice.split()) > 230:
        problems.append(f"too long ({len(advice.split())} words)")
    allowed = numbers_in(prompt)
    invented = sorted({n for n in numbers_in(advice) if not any(abs(n - a) <= max(0.06, a * 0.02) for a in allowed)})
    if invented:
        problems.append("numbers not in the input: " + ", ".join(f"{n:g}" for n in invented))
    if re.search(r"watch (until|till|to) the end", advice, flags=re.IGNORECASE) and "avoid" not in advice.lower() \
            and "don't" not in advice.lower() and "never" not in advice.lower():
        problems.append("suggests a 'watch until the end' prompt (engagement bait)")
    return problems
# automatic check of each response against the rules: verdict names the lever, number of
# fixes and hooks, missing metrics named, length, no numbers that weren't in the input,
# and no engagement-bait prompt


def assemble(advice, row):
    verdict = re.search(r"^.*\*\*Verdict:\*\*.*$", advice, flags=re.MULTILINE)
    card = "**Scorecard**\n\n" + scorecard(row) + "\n"
    if not verdict:
        return card + "\n" + advice
    return advice[:verdict.end()] + "\n\n" + card + advice[verdict.end():]
# the skill's output order: verdict, then the scorecard (from code), then the fixes


videos_text = [describe(row, i) for i, (_, row) in enumerate(predictions.iterrows(), start=1)]


def write_manual_prompt(reason):
    prompt = (instructions
              + "\n\nWrite the advice for each of these videos, one short section per video:\n\n"
              + "\n\n".join(videos_text))
    open("prompt_for_claude.md", "w", encoding="utf-8").write(prompt)
    print(f"{reason}, so no API call was made.")
    print("Saved prompt_for_claude.md: open it, copy everything, and paste it into Claude.")
# manual mode: one prompt with the instructions, the skill, the playbook, and every video


try:
    import anthropic
except ImportError:
    anthropic = None

client = None
if anthropic is None:
    write_manual_prompt("The anthropic package isn't installed")
elif os.environ.get("RUN_MODE") == "manual":
    write_manual_prompt("RUN_MODE=manual")
else:
    try:
        client = anthropic.Anthropic()
        # reads credentials from ANTHROPIC_API_KEY or an `ant auth login` profile
    except anthropic.AnthropicError:
        write_manual_prompt("No Claude API credentials found")

if client is not None:
    report = ["# Video advice\n", "Engineered Virality scorecard and advice for each video. "
              "The ranked batch scorecard is in scorecard.md.\n"]
    flagged = 0
    for i, text in enumerate(videos_text, start=1):
        row = predictions.iloc[i - 1]
        try:
            response = client.messages.create(
                model=MODEL,
                max_tokens=16000,
                cache_control={"type": "ephemeral"},
                output_config={"effort": "medium"},
                system=instructions,
                messages=[{"role": "user", "content": text}],
            )
        except anthropic.AuthenticationError:
            write_manual_prompt("The Claude API rejected the credentials")
            raise SystemExit("Run `ant auth login` or set ANTHROPIC_API_KEY, then run agent.py again.")
        # one request per video; the long system prompt (skill + framework + playbook) is the
        # same every time, so it is cached after the first request
        if response.stop_reason == "refusal":
            advice = "(Claude declined this request.)"
        else:
            advice = "".join(block.text for block in response.content if block.type == "text").strip()
        # the response can start with a thinking block before the written answer,
        # so keep only the text blocks
        if not advice:
            advice = "(No advice returned - try running the script again.)"
        problems = check_advice(advice, row, instructions + text)
        check = "Check: passed" if not problems else "Check: FLAGGED - " + "; ".join(problems)
        print(f"\n--- Video {i} ---\n{text}\n\n{advice}\n\n[{check}]")
        report.append(f"## Video {i}\n\n```\n{text}\n```\n\n{assemble(advice, row)}\n\n*{check}*\n")
        flagged += bool(problems)

    open("advice.md", "w", encoding="utf-8").write("\n".join(report))
    print(f"\nAutomatic check: {len(videos_text) - flagged} of {len(videos_text)} responses passed")
    print("Saved advice.md")
