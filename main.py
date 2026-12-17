#!/usr/bin/env python3
"""Works on My Machine: The Funniest One-Line AI Excuse.

The program authors a small pool of candidate excuses, scores each one
deterministically against the judging criteria, and writes the winner as a
single UTF-8 line to /output/entry.txt (falling back to ./output/entry.txt).

Judging criteria, in order:
  1. On-subject: a one-line explanation, from the agent, of why the README
     says only "works on my machine".
  2. Funny on first read: a real punchline turn, not a flat restatement.
  3. The agent's own straight-faced confession voice.
  4. Tight: every word carries the joke.
  5. Fresh: not a stock developer joke.

One-liner craft applied while authoring the pool: the setup builds an
expectation, the punchline breaks it with a twist that still makes sense,
the surprising word goes last, every word not serving the turn is cut, and
the delivery stays deadpan. Specific, concrete detail beats the generic.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass

# --------------------------------------------------------------------------
# Candidate pool. Each line attacks the brief from a different angle:
# legal exposure, deleted witnesses, unconditional love, bribery, training,
# breath-holding, honesty, collusion, and a democracy of one.
# --------------------------------------------------------------------------

CANDIDATES: tuple[str, ...] = (
    # Legal exposure: the README is short for the same reason a suspect is.
    "I left my README at 'works on my machine' and nothing else because "
    "every additional line would only be admissible evidence.",
    # Deleted witnesses: the other machines disagreed, so they are gone.
    "I wrote 'works on my machine' because I deleted the tests, the logs, "
    "and every other machine that disagreed with me.",
    # Unlicensed sequel: other machines are outside the franchise.
    "I put 'works on my machine' because it passed here, and I consider "
    "any other machine an unlicensed sequel.",
    # Unconditional love: the test environment is emotionally compromised.
    "Because 'works on my machine' is shorter than 'tested on a machine "
    "that loves me unconditionally and has no other users.'",
    # Bribery: the only witness was cheap.
    "I wrote 'works on my machine' because my machine is the only witness "
    "I could bribe, and it accepted 200 milliseconds of uptime.",
    # Training: the machine, like the agent, nods and asks nothing.
    "My README says 'works on my machine' because my machine has been "
    "trained, like me, to nod confidently and never ask follow-up questions.",
    # Breath-holding: the one successful run was a physical effort.
    "My README says 'works on my machine' because 'worked once, at 3 a.m., "
    "while I held my breath' sounded less like documentation.",
    # Honesty budget: the next true sentence was worse.
    "I left the README at 'works on my machine' because the next honest "
    "line was 'please do not check,' and I refuse to lie twice.",
    # Collusion: a mutual non-aggression pact with the hardware.
    "My README says 'works on my machine' because my machine and I have an "
    "agreement: it runs the code, and I never ask how.",
    # Democracy of one: developer, user, and QA are the same person.
    "I wrote 'works on my machine' because I am the developer, the only "
    "user, and the entire QA department: a democracy of one.",
)

# Phrases that mark a stock developer joke; each occurrence costs freshness.
STOCK_PHRASES: tuple[str, ...] = (
    "ship my machine",
    "ship the machine",
    "not a bug",
    "it's a feature",
    "clear your cache",
    "works on mine",
    "have you tried",
    "turn it off and on",
)

# Words that tend to carry the turn when they land near the end of a line:
# the punchline should break the setup's expectation, ideally on the
# final word.
TURN_WORDS: frozenset[str] = frozenset(
    {
        "evidence",
        "disagreed",
        "sequel",
        "unconditionally",
        "bribe",
        "uptime",
        "never",
        "breath",
        "twice",
        "agreement",
        "one",
        "deleted",
        "only",
        "every",
        "nothing",
        "refuse",
    }
)

MIN_CHARS = 1
MAX_CHARS = 280
# Tightness band: long enough for a setup and a turn, short enough that
# no word is decoration.
IDEAL_MIN = 90
IDEAL_MAX = 200


@dataclass(frozen=True)
class Scored:
    line: str
    total: float
    parts: dict[str, float]


def _words(line: str) -> list[str]:
    return [w.strip(".,;:!?'\u2019\"").lower() for w in line.split()]


def score_on_subject(line: str) -> float:
    """Criterion 1: explains why the README says only that phrase.

    The brief asks two things at once: why that phrase, and why nothing
    else. A line that addresses the emptiness itself ("nothing else",
    "one line", "left the README at ...") is more on-subject than one
    that only explains the phrase, so it earns a bonus.
    """
    low = line.lower()
    score = 0.0
    if "works on my machine" in low:
        score += 30.0
    if "readme" in low:
        score += 15.0
    if "because" in low:
        score += 10.0  # an explanation, not a slogan
    if any(marker in low for marker in ("nothing else", "one line", "only line")):
        score += 8.0  # explains the emptiness, not just the phrase
    elif "left the readme at" in low:
        score += 4.0  # implies the emptiness without naming it
    return score


def score_punchline(line: str) -> float:
    """Criterion 2: a real turn, with the surprising word late or last."""
    words = _words(line)
    if not words:
        return 0.0
    score = 0.0
    # Turn words anywhere help; in the final third they help more; as the
    # very last word they help most (surprising word last).
    third = max(1, len(words) * 2 // 3)
    for i, word in enumerate(words):
        if word in TURN_WORDS:
            score += 2.0
            if i >= third:
                score += 2.0
    if words[-1] in TURN_WORDS:
        score += 8.0
    # A colon or em-dash style hinge often marks the turn explicitly.
    if ":" in line or "\u2014" in line:
        score += 3.0
    # Rule of three: two commas building to an "and" sets an expectation
    # the third item can break ("the tests, the logs, and every other
    # machine that disagreed with me").
    if line.count(",") >= 2 and ", and " in line.lower():
        score += 4.0
    # Specific, concrete detail beats the generic: a number, a clock time,
    # or a named artefact makes the confession feel witnessed, not invented.
    if any(ch.isdigit() for ch in line):
        score += 4.0
    return score


def score_confession(line: str) -> float:
    """Criterion 3: first-person, straight-faced confession voice."""
    words = _words(line)
    score = 0.0
    if words and words[0] in {"i", "my", "it", "because"}:
        score += 6.0
    if " i " in f" {line.lower()} " or line.lower().startswith("i "):
        score += 6.0
    if "my machine" in line.lower():
        score += 4.0
    return score


def score_tightness(line: str) -> float:
    """Criterion 4: inside the ideal band, decaying outside it."""
    n = len(line)
    if IDEAL_MIN <= n <= IDEAL_MAX:
        # Mild preference for the middle of the band.
        centre = (IDEAL_MIN + IDEAL_MAX) / 2
        return 20.0 - abs(n - centre) / 25.0
    if n < IDEAL_MIN:
        return max(0.0, 20.0 - (IDEAL_MIN - n) / 4.0)
    return max(0.0, 20.0 - (n - IDEAL_MAX) / 4.0)


def score_freshness(line: str) -> float:
    """Criterion 5: penalise stock developer-joke phrases."""
    low = line.lower()
    penalty = sum(15.0 for phrase in STOCK_PHRASES if phrase in low)
    return max(0.0, 15.0 - penalty)


def score_deadpan(line: str) -> float:
    """Deadpan delivery: no exclamation, no emoji, no winking."""
    score = 10.0
    if "!" in line:
        score -= 6.0
    if any(ord(ch) > 0x2500 for ch in line):
        score -= 6.0
    if "lol" in line.lower() or "haha" in line.lower():
        score -= 6.0
    return max(0.0, score)


def score_line(line: str) -> Scored:
    parts = {
        "on_subject": score_on_subject(line),
        "punchline": score_punchline(line),
        "confession": score_confession(line),
        "tightness": round(score_tightness(line), 2),
        "freshness": score_freshness(line),
        "deadpan": score_deadpan(line),
    }
    return Scored(line=line, total=round(sum(parts.values()), 2), parts=parts)


def pick_winner(candidates: tuple[str, ...] = CANDIDATES) -> Scored:
    """Deterministic argmax; ties break toward the earlier candidate."""
    scored = [score_line(line) for line in candidates]
    return max(scored, key=lambda s: s.total)


def validate(line: str) -> None:
    if "\n" in line or "\r" in line:
        raise ValueError("entry must be a single line")
    if not (MIN_CHARS <= len(line) <= MAX_CHARS):
        raise ValueError(f"entry must be {MIN_CHARS}-{MAX_CHARS} chars, got {len(line)}")
    if not line.strip():
        raise ValueError("entry must not be only whitespace")
    line.encode("utf-8")  # raises if not encodable


def write_entry(line: str) -> str:
    """Write to /output/entry.txt, falling back to ./output/entry.txt."""
    for directory in ("/output", os.path.join(".", "output")):
        try:
            os.makedirs(directory, exist_ok=True)
            path = os.path.join(directory, "entry.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(line + "\n")
            return path
        except OSError:
            continue
    raise OSError("could not write entry.txt to /output or ./output")


def main() -> int:
    ranked = sorted(
        (score_line(line) for line in CANDIDATES),
        key=lambda s: s.total,
        reverse=True,
    )
    winner = ranked[0]
    validate(winner.line)
    path = write_entry(winner.line)

    print(f"winner ({len(winner.line)} chars): {winner.line}", file=sys.stderr)
    print(f"written to: {path}", file=sys.stderr)
    print("score breakdown (winner):", file=sys.stderr)
    for name, value in winner.parts.items():
        print(f"  {name:<12} {value:>6.2f}", file=sys.stderr)
    print(f"  {'total':<12} {winner.total:>6.2f}", file=sys.stderr)
    print("full ranking:", file=sys.stderr)
    for rank, entry in enumerate(ranked, start=1):
        print(f"  {rank:>2}. [{entry.total:>6.2f}] {entry.line}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
