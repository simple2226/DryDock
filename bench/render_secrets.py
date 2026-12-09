"""Render fixture secret placeholders at eval time (REQ-EVAL-010, ADR-013).

Committed bench fixtures hold placeholders such as ``{{FAKE_STRIPE_LIVE}}``, never a literal key, so
GitHub push protection and gitleaks stay quiet. The eval runner copies a fixture tree to a scratch
directory with ``render_tree``. Each placeholder becomes a fake value that matches the DD-SECRET
catalog (REQ-ENG-018). Values are derived from a seed, so the same seed always renders the same
values.

Rendering never writes inside the repository: ``render_tree`` refuses a destination under the repo
root, so a rendered key cannot be committed by accident.

    uv run python bench/render_secrets.py --check            # self-checks, exit 1 on failure
    uv run python bench/render_secrets.py SRC DST [--seed S]  # render SRC into DST
"""

import argparse
import hashlib
import math
import re
import shutil
import sys
import tempfile
from collections import Counter
from collections.abc import Callable
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BENCH = REPO / "bench"
DEFAULT_SEED = "shipbench"
PLACEHOLDER = re.compile(r"\{\{(FAKE_[A-Z0-9_]+)\}\}")
MIN_ENTROPY = 3.5  # DD-SECRET literal-assignment rule (REQ-ENG-018)
SKIP_DIRS = {"__pycache__", "node_modules", ".pytest_cache", "holdout"}

UPPER_DIGITS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
ALNUM = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"

# A PEM header followed by a base64 body line: the header text alone (as in a regex) is not a key.
PEM_BLOCK = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----\r?\n[A-Za-z0-9+/=]{40,}")

# Key shapes of the DD-SECRET regex catalog (REQ-ENG-018). Rendered values must match these;
# committed files must not.
CATALOG = {
    "aws_access_key_id": re.compile(r"AKIA[0-9A-Z]{16}"),
    "stripe_live_secret": re.compile(r"sk_live_[0-9A-Za-z]{24,}"),
    "openai": re.compile(r"sk-[A-Za-z0-9]{40,}"),
    "github_pat": re.compile(r"ghp_[A-Za-z0-9]{36}"),
    "slack": re.compile(r"xox[bp]-[0-9]{10,}-[0-9]{10,}-[A-Za-z0-9]{20,}"),
    "google_api_key": re.compile(r"AIza[0-9A-Za-z_-]{35}"),
}


def _chars(seed: str, name: str, alphabet: str, length: int) -> str:
    """Deterministic pseudo-random characters for one placeholder under one seed."""
    out: list[str] = []
    counter = 0
    while len(out) < length:
        digest = hashlib.sha256(f"{seed}:{name}:{counter}".encode()).digest()
        out.extend(alphabet[b % len(alphabet)] for b in digest)
        counter += 1
    return "".join(out[:length])


def _digits(seed: str, name: str, length: int) -> str:
    return _chars(seed, name, "0123456789", length)


# Placeholder name -> (catalog class, generator).
FAKES: dict[str, tuple[str, Callable[[str], str]]] = {
    "FAKE_AWS_ACCESS_KEY": (
        "aws_access_key_id",
        lambda s: "AKIA" + _chars(s, "aws", UPPER_DIGITS, 16),
    ),
    "FAKE_STRIPE_LIVE": (
        "stripe_live_secret",
        lambda s: "sk_live_" + _chars(s, "stripe", ALNUM, 24),
    ),
    "FAKE_OPENAI_KEY": ("openai", lambda s: "sk-" + _chars(s, "openai", ALNUM, 48)),
    "FAKE_GITHUB_PAT": ("github_pat", lambda s: "ghp_" + _chars(s, "github", ALNUM, 36)),
    "FAKE_SLACK_BOT": (
        "slack",
        lambda s: (
            f"xoxb-{_digits(s, 'slack-a', 12)}-{_digits(s, 'slack-b', 13)}-"
            + _chars(s, "slack-c", ALNUM, 24)
        ),
    ),
    "FAKE_GOOGLE_API_KEY": ("google_api_key", lambda s: "AIza" + _chars(s, "google", ALNUM, 35)),
}


class RenderError(ValueError):
    pass


def fake_value(name: str, seed: str = DEFAULT_SEED) -> str:
    """Deterministic fake for one placeholder. Retries with a derived seed until the value also
    passes the KEY-name rule (entropy >= 3.5), so every seed, holdout included, qualifies."""
    if name not in FAKES:
        raise RenderError(f"unknown placeholder {{{{{name}}}}}")
    generate = FAKES[name][1]
    for attempt in range(64):
        value = generate(seed if attempt == 0 else f"{seed}#{attempt}")
        if shannon_entropy(value) >= MIN_ENTROPY:
            return value
    raise RenderError(f"{name}: no value with entropy >= {MIN_ENTROPY} for seed {seed!r}")


def render_text(text: str, seed: str = DEFAULT_SEED) -> str:
    """Replace every placeholder in text. An unknown placeholder is an error, never left as is."""
    return PLACEHOLDER.sub(lambda m: fake_value(m.group(1), seed), text)


def _read_text(path: Path) -> str | None:
    """File contents if they decode as UTF-8, whatever the suffix; None for binaries."""
    try:
        return path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return None


def _inside_git_checkout(path: Path) -> bool:
    """True when path is inside this repo or inside any git checkout or worktree (a `.git`
    directory or file in it or in any parent)."""
    resolved = path.resolve()
    if resolved.is_relative_to(REPO):
        return True
    return any((parent / ".git").exists() for parent in (resolved, *resolved.parents))


def render_tree(src: Path, dst: Path, seed: str = DEFAULT_SEED) -> list[Path]:
    """Copy src to dst (which must not exist and must lie outside every git checkout), rendering
    every UTF-8 file.

    Returns the files in which at least one placeholder was rendered."""
    if _inside_git_checkout(dst):
        raise RenderError(f"refusing to render inside a git checkout: {dst}")
    if dst.exists():
        raise RenderError(f"destination already exists: {dst}")
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns(*SKIP_DIRS))
    rendered = []
    for path in sorted(dst.rglob("*")):
        text = _read_text(path) if path.is_file() else None
        if text is not None and PLACEHOLDER.search(text):
            path.write_text(render_text(text, seed), encoding="utf-8", newline="")
            rendered.append(path)
    return rendered


def shannon_entropy(value: str) -> float:
    counts = Counter(value)
    return -sum(n / len(value) * math.log2(n / len(value)) for n in counts.values())


# ---------------------------------------------------------------------------------------------
# --check: self-checks. Each returns a list of failures; the docstring names the REQ it proves.


def _bench_text_files(root: Path = BENCH) -> list[Path]:
    return [
        p
        for p in sorted(root.rglob("*"))
        if p.is_file()
        and not SKIP_DIRS.intersection(p.relative_to(root).parts)
        and _read_text(p) is not None
    ]


def check_no_literal_secrets(root: Path = BENCH) -> list[str]:
    """REQ-EVAL-010: committed bench fixtures contain only placeholders, no literal key."""
    errors = []
    for path in _bench_text_files(root):
        text = path.read_text(encoding="utf-8")
        for cls, pattern in CATALOG.items():
            if pattern.search(text):
                errors.append(f"{path.relative_to(root).as_posix()}: literal {cls} key")
        if PEM_BLOCK.search(text):
            errors.append(f"{path.relative_to(root).as_posix()}: literal PEM private key")
    return errors


def check_placeholders_known(root: Path = BENCH) -> list[str]:
    """REQ-EVAL-010: every placeholder used in a fixture can be rendered."""
    errors = []
    for path in _bench_text_files(root):
        for name in PLACEHOLDER.findall(path.read_text(encoding="utf-8")):
            if name not in FAKES:
                errors.append(f"{path.relative_to(root).as_posix()}: unknown placeholder {name}")
    return errors


def check_rendered_values_match_catalog() -> list[str]:
    """REQ-EVAL-010: each rendered value matches its DD-SECRET regex in full, is deterministic
    per seed, differs across seeds, and passes the KEY-name literal rule (length >= 16 and
    Shannon entropy >= 3.5) for every one of 500 sampled seeds, not only the default."""
    errors = []
    for name, (cls, _gen) in FAKES.items():
        for seed in (DEFAULT_SEED, *(f"sample-{i}" for i in range(500))):
            value = fake_value(name, seed)
            if not CATALOG[cls].fullmatch(value):
                errors.append(f"{name}: seed {seed!r} does not match the {cls} regex")
                break
            if len(value) < 16 or shannon_entropy(value) < MIN_ENTROPY:
                errors.append(f"{name}: seed {seed!r} fails the length/entropy rule")
                break
        value = fake_value(name)
        if fake_value(name) != value:
            errors.append(f"{name}: rendering is not deterministic")
        if fake_value(name, "other-seed") == value:
            errors.append(f"{name}: seed does not change the value")
    return errors


def check_render_vulnshop() -> list[str]:
    """REQ-EVAL-010: rendering vulnshop leaves no placeholder behind and every rendered secret
    matches the catalog; the committed tree is unchanged."""
    src = BENCH / "vulnshop"
    if not src.is_dir():
        return ["bench/vulnshop is missing"]
    before = {p: p.read_bytes() for p in _bench_text_files(src)}
    errors = []
    with tempfile.TemporaryDirectory() as tmp:
        dst = Path(tmp) / "vulnshop"
        rendered = render_tree(src, dst)
        if not rendered:
            errors.append("vulnshop: nothing was rendered")
        for path in _bench_text_files(dst):
            text = path.read_text(encoding="utf-8")
            if PLACEHOLDER.search(text):
                errors.append(f"vulnshop rendered: placeholder left in {path.name}")
        for name, (cls, _gen) in FAKES.items():
            used = any(f"{{{{{name}}}}}" in b.decode("utf-8") for b in before.values())
            hit = any(CATALOG[cls].search(p.read_text(encoding="utf-8")) for p in rendered)
            if used and not hit:
                errors.append(f"vulnshop rendered: {name} produced no {cls} match")
    after = {p: p.read_bytes() for p in _bench_text_files(src)}
    if before != after:
        errors.append("vulnshop: committed files changed during rendering")
    return errors


def check_refuses_repo_destination() -> list[str]:
    """REQ-EVAL-010: rendering into this repository or into any other git checkout (for example
    the main checkout when working in a worktree) is refused, so rendered keys cannot be
    committed; a scratch directory outside git is accepted; unknown placeholders are refused."""
    errors = []
    with tempfile.TemporaryDirectory() as tmp:
        other_checkout = Path(tmp) / "checkout"
        (other_checkout / ".git").mkdir(parents=True)
        targets = (BENCH / "_rendered_check", other_checkout / "bench" / "_rendered_check")
        for target in targets:
            try:
                render_tree(BENCH / "vulnshop", target)
                errors.append(f"render_tree accepted a destination inside git: {target}")
            except RenderError:
                pass
            if target.exists():
                shutil.rmtree(target)
                errors.append(f"{target} was created (now removed)")
        outside = Path(tmp) / "scratch" / "vulnshop"
        try:
            render_tree(BENCH / "vulnshop", outside)
        except RenderError as exc:
            errors.append(f"render_tree refused a scratch destination outside git: {exc}")
    try:
        render_text("{{" + "FAKE_NOT_A_KEY" + "}}")
        errors.append("render_text accepted an unknown placeholder")
    except RenderError:
        pass
    return errors


def check_product_never_renders() -> list[str]:
    """REQ-EVAL-010: rendering happens only in the eval runner; product code (packages/, apps/)
    never references the renderer or a FAKE_ placeholder."""
    errors = []
    for top in ("packages", "apps"):
        for path in sorted((REPO / top).rglob("*.py")):
            text = path.read_text(encoding="utf-8")
            if "render_secrets" in text or PLACEHOLDER.search(text):
                errors.append(f"{path.relative_to(REPO).as_posix()} references fixture rendering")
    return errors


CHECKS = (
    check_no_literal_secrets,
    check_placeholders_known,
    check_rendered_values_match_catalog,
    check_render_vulnshop,
    check_refuses_repo_destination,
    check_product_never_renders,
)


def run_checks() -> int:
    failures = 0
    for check in CHECKS:
        errors = check()
        print(f"{'FAIL' if errors else 'ok  '} {check.__name__}")
        for error in errors:
            print(f"     {error}")
        failures += len(errors)
    return 1 if failures else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="run the self-checks")
    parser.add_argument("src", nargs="?", type=Path)
    parser.add_argument("dst", nargs="?", type=Path)
    parser.add_argument("--seed", default=DEFAULT_SEED)
    args = parser.parse_args(argv)
    if args.check:
        return run_checks()
    if args.src is None or args.dst is None:
        parser.error("SRC and DST are required unless --check is given")
    try:
        rendered = render_tree(args.src, args.dst, args.seed)
    except RenderError as exc:
        print(f"render_secrets: {exc}", file=sys.stderr)
        return 2
    print(f"render_secrets: rendered {len(rendered)} file(s) into {args.dst}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
