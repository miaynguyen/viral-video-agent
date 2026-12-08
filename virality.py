import importlib.util
import re
from pathlib import Path

# ---------------------------------------------------------
# Bridge to the Engineered Virality skill
# ---------------------------------------------------------
# The skill lives in .claude/skills/engineered-virality so Claude Code picks it up
# when this repo is open. This module loads its scorer and its text so predict.py
# and agent.py use the skill directly instead of keeping their own copies of the
# targets and the gate order.

SKILL_DIR = Path(__file__).parent / ".claude" / "skills" / "engineered-virality"

_spec = importlib.util.spec_from_file_location("analyze_posts", SKILL_DIR / "scripts" / "analyze_posts.py")
scorer = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(scorer)

TARGETS = scorer.TARGETS  # metric -> (operator, target, creative lever)
load = scorer.load  # reads CSV, TSV, XLSX or JSON
map_columns = scorer.map_columns  # matches column names loosely (avg_watch, Avg watch time, ...)
score = scorer.score  # scores each post against the targets and picks its primary fix
report = scorer.report  # the skill's markdown scorecard

METRIC_LABELS = {
    "skip_rate": "Skip rate",
    "retention_5s": "5s retention",
    "share_rate": "Share rate",
    "avg_watch_time": "Average watch time",
}
# the four framework metrics, in the skill's gate order


def skill_text():
    """The skill's instructions (without the frontmatter) and its framework notes."""
    body = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    body = re.sub(r"\A---.*?---\s*", "", body, flags=re.DOTALL)
    framework = (SKILL_DIR / "references" / "framework.md").read_text(encoding="utf-8")
    return body, framework
