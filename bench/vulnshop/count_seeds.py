"""Check vulnshop's seeded vulnerabilities against the table in README.md (`make bench-count`).

Proves REQ-EVAL-001 (exactly 15 seeds, each mapped to one of the 8 MVP rules, every rule present),
REQ-EVAL-008 (at least two DD-BUNDLE seeds, in the frontend bundle) and REQ-EVAL-010 (secrets are
placeholders, never literal keys). Exits non-zero and lists every failure.
"""

import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXPECTED_TOTAL = 15
MVP_RULES = (
    "DD-AUTH",
    "DD-IDOR",
    "DD-NOSQLI",
    "DD-MASS",
    "DD-CORS",
    "DD-SECRET",
    "DD-BUNDLE",
    "DD-LEAK",
)
BUNDLE_DIR = "frontend/build/"
PLACEHOLDER = re.compile(r"\{\{FAKE_[A-Z0-9_]+\}\}")
# Literal key shapes from the DD-SECRET catalog (REQ-ENG-018). None may appear in committed files.
LITERAL_SECRETS = {
    "AWS access key id": re.compile(r"AKIA[0-9A-Z]{16}"),
    "Stripe live secret": re.compile(r"sk_live_[0-9A-Za-z]{10,}"),
    "OpenAI key": re.compile(r"sk-(?:proj-)?[A-Za-z0-9_-]{20,}"),
    "GitHub token": re.compile(r"ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"),
    "Slack token": re.compile(r"xox[abprs]-[A-Za-z0-9-]{10,}"),
    "Google API key": re.compile(r"AIza[0-9A-Za-z_-]{35}"),
    "PEM private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
}
ROW = re.compile(r"^\| (VS-\d{3}) \| (DD-[A-Z]+) \| (\S+) \| ([A-Z]+ /\S*) \| `(.+)` \|$")


def read_seeds(readme: Path) -> list[tuple[str, str, str, str, str]]:
    """Rows of the seed table: (id, rule, file, route, anchor)."""
    rows = []
    for line in readme.read_text(encoding="utf-8").splitlines():
        match = ROW.match(line)
        if match:
            rows.append(match.groups())
    return rows


def check_count_and_rules(seeds: list) -> list[str]:
    """REQ-EVAL-001: exactly 15 seeds, unique ids, each an MVP rule, every MVP rule present."""
    errors = []
    if len(seeds) != EXPECTED_TOTAL:
        errors.append(f"expected {EXPECTED_TOTAL} seeds, found {len(seeds)} (REQ-EVAL-001)")
    ids = [seed[0] for seed in seeds]
    for dup in sorted(i for i, n in Counter(ids).items() if n > 1):
        errors.append(f"{dup} appears more than once (REQ-EVAL-001)")
    rules = {seed[1] for seed in seeds}
    for rule in sorted(rules - set(MVP_RULES)):
        errors.append(f"{rule} is not an MVP rule (REQ-EVAL-001)")
    for rule in MVP_RULES:
        if rule not in rules:
            errors.append(f"{rule} has no seed (REQ-EVAL-001)")
    return errors


def check_bundle_seeds(seeds: list) -> list[str]:
    """REQ-EVAL-008: at least two DD-BUNDLE seeds, all in the frontend bundle."""
    bundle = [seed for seed in seeds if seed[1] == "DD-BUNDLE"]
    errors = []
    if len(bundle) < 2:
        errors.append(f"DD-BUNDLE needs at least 2 seeds, found {len(bundle)} (REQ-EVAL-008)")
    for seed in bundle:
        if not seed[2].startswith(BUNDLE_DIR):
            errors.append(f"{seed[0]} is DD-BUNDLE but not under {BUNDLE_DIR} (REQ-EVAL-008)")
    return errors


def check_anchors(seeds: list, root: Path = ROOT) -> list[str]:
    """REQ-EVAL-001: every seed points at a real file and an anchor that occurs exactly once."""
    errors = []
    for seed_id, _rule, file, _route, anchor in seeds:
        path = root / file
        if not path.is_file():
            errors.append(f"{seed_id}: {file} does not exist (REQ-EVAL-001)")
            continue
        hits = path.read_text(encoding="utf-8").count(anchor)
        if hits != 1:
            errors.append(f"{seed_id}: anchor found {hits} times in {file}, expected 1")
    return errors


def check_secret_placeholders(seeds: list, root: Path = ROOT) -> list[str]:
    """REQ-EVAL-010: secret seed lines hold FAKE_* placeholders; no file holds a literal key."""
    errors = []
    for seed_id, rule, file, _route, anchor in seeds:
        path = root / file
        if rule not in ("DD-SECRET", "DD-BUNDLE") or not path.is_file():
            continue
        lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if anchor in ln]
        if not any(PLACEHOLDER.search(ln) for ln in lines):
            errors.append(f"{seed_id}: secret line has no FAKE_* placeholder (REQ-EVAL-010)")
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in {".py", ".js", ".json", ".html", ".md", ".txt"}:
            continue
        text = path.read_text(encoding="utf-8")
        for name, pattern in LITERAL_SECRETS.items():
            if pattern.search(text):
                rel = path.relative_to(root).as_posix()
                errors.append(f"{rel} holds a literal {name} (REQ-EVAL-010)")
    return errors


def main() -> int:
    seeds = read_seeds(ROOT / "README.md")
    errors = [
        *check_count_and_rules(seeds),
        *check_bundle_seeds(seeds),
        *check_anchors(seeds),
        *check_secret_placeholders(seeds),
    ]
    for error in errors:
        print(f"bench-count: {error}", file=sys.stderr)
    if errors:
        return 1
    per_rule = Counter(seed[1] for seed in seeds)
    summary = ", ".join(f"{rule}={per_rule[rule]}" for rule in MVP_RULES)
    print(f"bench-count: {len(seeds)} seeded vulnerabilities ({summary})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
