---
name: engineered-virality
description: Analyze short-form social video performance (Reels, TikTok, Shorts) using the Engineered Virality framework — skip rate, share rate, watch time, retention, Tok distribution stages — and turn the numbers into hook and content fixes. Use when the user shares post analytics, screenshots, CSV exports, or asks why a post did or didn't take off.
---

# Engineered Virality — social data analysis

Framework source: IDSN 579 SMI 5, "Engineered Virality" (Prof. Thomas Dadourian). Full notes, the case study and the content process are in `references/framework.md`. Read it before the first analysis in a session.

## The core model

1. **The platform reads the content** (spoken words, on-screen text, visuals, audio, topic) **and the account** (profile, what it engages with, who usually engages with it, account standing).
2. **It tests the post in widening rings:** test audience → micro "Tok" → macro Tok (or several) → the masses. A post that stalls around ~300 views never left the test audience. **If the algorithm can't tell where to put a post, it doesn't put it anywhere** — so clear topic signals (SEO) matter.
3. **Each ring is passed on a few metrics, each tied to a creative lever:**

| Metric | Target | Creative lever |
|---|---|---|
| Skip rate (left in first 3s) | < 40% (thumbstop > 60%) | Hook |
| Share rate | > 6% | Value of content |
| Average watch time | > 21s | Value, retention tactics, hook |
| Retention at 5s | ≥ 50% still watching | Value, retention tactics, hook |

Skip rate is the first gate on Instagram. In the lecture's case study, two posts from the same account had similar watch time; the one with ~32% skip rate and ~6% share rate hit 3M+ views, the one at ~42% skip and ~4% share stopped at ~74K. Lead with skip rate and share rate.

## Workflow

1. **Get the data.** Accept a CSV/XLSX export, pasted numbers, or analytics screenshots (read the numbers off the image; say which you couldn't read). Useful fields: views, reach, skip rate or views past 3s, avg watch time, video length, shares, saves, likes, comments, follows, retention at 5s, follower vs non-follower split, traffic sources (For You / search / profile), posting time, hook text, topic.
2. **Run the scorer** for anything more than one or two posts:
   ```bash
   python3 scripts/analyze_posts.py data.csv --out report.md --json scored.json
   ```
   It normalizes column names, converts counts to rates, scores each post against the targets, estimates the distribution stage, names the weakest lever, and ranks posts. Check its column-mapping printout; rename columns if something wasn't picked up.
3. **Diagnose per post**, in this order:
   - **Skip rate first.** Above 40% means the hook failed; nothing downstream matters much.
   - **Retention at 5s / curve shape.** A cliff in the first seconds means hook; a steady slide later means pacing. Suggest an **open loop** (cliffhanger, mystery, promised payoff, delayed reveal) to carry viewers to the end.
   - **Watch time vs length.** Under 21s on a long video means a weak middle; on a 10s video, look at completion and loops instead of the 21s target.
   - **Share rate.** Below 6% means the content isn't worth passing on: sharpen the value (useful, funny, identity-affirming for the niche).
   - **Distribution stage.** Use the follower/non-follower split and For You share. Mostly followers + low views = still in the test ring. High non-follower share = it broke into a Tok.
   - **Search / SEO.** Search traffic, or TikTok showing a specific keyword suggestion above comments, means the platform categorized it. "Find related content" there suggests it couldn't.
4. **Compare across posts.** Group by hook type, topic, format, length or posting time and show which pattern clears the targets. Separate hook problems from value problems.
5. **Turn findings into next content**, using the lecture's process:
   - **Simulation over synthesis when stuck:** take a hook or structure that already worked (in their own data or the niche) and put new "meat" in the body.
   - Write 3 new hooks aimed at the weakest lever, in CMS-ready form (Hook/Idea → Greenlit → Writing → Pre-Production → Production → Editing → Published).
   - Research reminder: a warmed-up, niche-trained account's FYP is the best source of proven formats.

## Output

- Lead with the one-line verdict: which gate the post(s) failed and the lever to pull.
- Then a compact scorecard (metric, value, target, pass/miss), then 2–4 specific fixes.
- For a batch, include a ranked table and the pattern that separates winners from losers. Chart it (skip rate vs share rate with the target lines, views on point size) when there are enough posts.
- Separate what the data shows from what you infer. Don't invent numbers that aren't in the export; say what's missing and what it would tell you.
- Targets are the lecture's rules of thumb for Instagram Reels and TikTok, not platform-published thresholds. Say so when a post sits right at a line.
