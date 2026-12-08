# Short-Form Video Playbook

Tactics for each creative lever in the Engineered Virality framework (the skill in `.claude/skills/engineered-virality`). The scorer checks every video against the framework's targets in gate order — skip rate, then 5s retention, then share rate, then average watch time — and the first target a video misses is its primary fix. The agent takes its tactics from the section for that lever. Every tactic is a hypothesis to test on the next video.

## Why these metrics

Meta's explanation of Facebook Reels ranking says it predicts how long a viewer will watch a reel, using signals such as how many times others watched it to completion, and whether a viewer will share, like or comment. Watch time and shares feed distribution directly.
Source: Meta Transparency Center, "Facebook Reels AI system" (https://transparency.meta.com/features/explaining-ranking/fb-reels/)

The framework puts skip rate first and share rate second on Instagram. TikTok's "What impacts your views" panel lists, in order: skip rate, share rate, like rate, save rate, repost rate, comment rate. In the lecture's case study, two posts from the same account had similar watch time; the one at ~32% skip and ~6% share passed 3M views, the one at ~42% skip and ~4% share stopped near 74K.

| Lever | Metric | Target |
|---|---|---|
| Hook | Skip rate (left in the first 3 seconds) | under 40% |
| Hook / first 5s | Retention at 5 seconds | 50% or more still watching |
| Value of content | Share rate | over 6% |
| Retention tactics | Average watch time | over 21 s (videos under 21 s: 70% of the length watched) |

---

## 1. Hook — skip rate and 5s retention

**What a miss means:** viewers swipe away before the video starts paying off. The first frame and first line didn't earn the next three seconds.

**Tactics**
1. **Open on the most interesting moment.** Meta's creator guidance says the first few seconds decide whether viewers keep watching, and recommends checking the retention curve to see where people drop off. Start on the result, the reaction or the surprising line, not an introduction.
2. **Put a person speaking on screen right away.** An Emplifi analysis of Facebook Reels found that videos with human speech in the first 3 seconds had about 25% higher 10-second retention than music-only videos, and a person on screen in the first 3 seconds lifted 10-second retention by about 10%.
3. **Open a loop in the first line.** Leave part of the story unresolved so the viewer has a reason to stay. Four kinds: a cliffhanger ("I was about to sign the deal of my life… but then…"), a mystery ("There's one decision every great leader makes, but almost nobody talks about it"), a promised payoff ("By the end, you'll know the three words that…"), a delayed reveal ("I'll share the biggest mistake I ever made — but not until the end").
4. **Simulate a hook that already worked.** Keep the structure of a proven hook from your own top posts or the niche and change the "meat": "AVOID these three drinks because they can make your skin look older" → "AVOID these 3 things because they will make your skin look older".

**Avoid:** explicit "watch until the end" prompts. Meta lists these as engagement bait unless the payoff is genuinely meaningful.

---

## 2. Retention tactics — average watch time

**What a miss means:** viewers get past the hook but leave before the end. The middle drags, or the payoff arrives too early.

**Tactics**
1. **Keep the hook's loop open until the end.** Deliver the payoff the first line promised near the end, not halfway through. A drop in the middle of the retention curve usually means the payoff came early or the topic changed.
2. **Cut the video to one idea.** Trim setup, repeated points and slow transitions. If the retention curve slides steadily with no single drop, the fix is tighter pacing.
3. **End on the payoff and connect back to the start.** Finish right after the payoff, with no long outro. An ending that closes the hook's question, or loops into the first frame, encourages viewers to finish and rewatch.
4. **For videos under 21 seconds, build for the loop.** Short videos are judged on the share of the length watched (70% or more). A clean loop point and a final beat that sends the viewer back to the start lift it.

---

## 3. Value of content — share rate

**What a miss means:** people watch but don't send it to anyone. It lacks an emotional charge, a useful takeaway, or a "this is so you" moment.

**Tactics**
1. **Aim for high-arousal emotion.** Berger and Milkman (Journal of Marketing Research, 2012) found that content evoking high-arousal emotions (awe, amusement, surprise, even anxiety) is shared more than low-arousal content (contentment, sadness). Positive high-arousal content is the safest bet for a brand.
2. **Make it about the viewer's friend.** Frame the content around a relatable situation or a specific type of person ("for anyone who…") so viewers think of someone to send it to.
3. **Give one useful takeaway worth passing on.** A clear, practical tip or a surprising fact gives people a reason to share it as help.
4. **Make it identity-affirming for the niche.** Content that says something the niche recognizes about itself gets sent inside that community.

---

## 4. Distribution and topic signals

Use this section when a post stalls early, whatever its scorecard says.

- **~300 views means the post never left the test audience.** The platform tests a post in widening rings: test audience → micro community ("Tok") → macro community → the masses.
- **If the algorithm can't tell where to put a post, it doesn't put it anywhere.** Say the topic in the first spoken line, put it in on-screen text and in the caption, and keep one topic per post. On TikTok, a specific keyword suggestion above the comments means the post was categorized; a generic "Find related content" means it wasn't.
- **Warm up every new account.** Follow and engage in the niche, skip off-niche content, and once the For You page is trained, save the top-performing posts into a content bank as research.

---

## When nothing is working: simulation over synthesis

Synthesis is making something new from your own taste. Simulation is taking something that already worked and reusing its structure, moving it to another medium, or borrowing its hook. When a lever won't move, keep a proven hook and change the body.

---

## Sources
- Engineered Virality lecture (IDSN 579 SMI 5, Prof. Thomas Dadourian, USC Iovine and Young Academy): targets, gate order, case study, open loops, simulation, distribution rings. Notes in `.claude/skills/engineered-virality/references/framework.md`.
- Meta Transparency Center, Facebook Reels ranking explanation: https://transparency.meta.com/features/explaining-ranking/fb-reels/
- Meta for Creators, video best practices: https://creators.facebook.com/three-video-best-practices/
- Emplifi, Facebook Reels data (human speech and presence): https://emplifi.io/resources/facebook-reels-data/
- Social Media Today, Meta's monetization tips (engagement bait): https://www.socialmediatoday.com/news/meta-shares-new-facebook-content-monetization-tips/816163/
- Berger, J. & Milkman, K. (2012). What Makes Online Content Viral? Journal of Marketing Research, 49(2): https://faculty.wharton.upenn.edu/wp-content/uploads/2011/11/Virality.pdf
