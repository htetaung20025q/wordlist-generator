#!/usr/bin/env python3
"""Wordlist generator.

A flexible command-line wordlist generator for authorized security testing
(password audits, fuzzing, CTFs). Two modes:

  brute    Generate every combination from a character set within a length range.
  mutate   Build a targeted wordlist by mutating a set of base words
           (case variations, leetspeak, prefixes/suffixes, appended numbers/dates).

Output streams line by line, so very large wordlists do not need to fit in memory.
Use responsibly and only against systems you own or are explicitly permitted to test.
"""

from __future__ import annotations

import argparse
import itertools
import string
import sys
from typing import Iterable, Iterator


# --- character set helpers ---------------------------------------------------

CHARSET_PRESETS = {
    "lower": string.ascii_lowercase,
    "upper": string.ascii_uppercase,
    "digits": string.digits,
    "alpha": string.ascii_letters,
    "alnum": string.ascii_letters + string.digits,
    "symbols": "!@#$%^&*()-_=+",
    "all": string.ascii_letters + string.digits + "!@#$%^&*()-_=+",
}

LEET_MAP = {
    "a": ["a", "@", "4"],
    "e": ["e", "3"],
    "i": ["i", "1", "!"],
    "o": ["o", "0"],
    "s": ["s", "$", "5"],
    "t": ["t", "7"],
    "l": ["l", "1"],
    "b": ["b", "8"],
    "g": ["g", "9"],
}


def build_charset(preset: str | None, custom: str | None) -> str:
    """Combine a named preset and/or an explicit set of characters."""
    chars = ""
    if preset:
        for name in preset.split(","):
            name = name.strip()
            if name not in CHARSET_PRESETS:
                raise ValueError(
                    f"unknown charset preset '{name}'. "
                    f"choose from: {', '.join(CHARSET_PRESETS)}"
                )
            chars += CHARSET_PRESETS[name]
    if custom:
        chars += custom
    # de-duplicate while preserving order
    seen: dict[str, None] = {}
    for c in chars:
        seen.setdefault(c, None)
    return "".join(seen)


# --- brute force mode --------------------------------------------------------

def brute_force(charset: str, min_len: int, max_len: int) -> Iterator[str]:
    """Yield every string over `charset` with length in [min_len, max_len]."""
    if not charset:
        raise ValueError("character set is empty")
    if min_len < 1 or max_len < min_len:
        raise ValueError("require 1 <= min_len <= max_len")
    for length in range(min_len, max_len + 1):
        for combo in itertools.product(charset, repeat=length):
            yield "".join(combo)


def count_brute_force(charset: str, min_len: int, max_len: int) -> int:
    n = len(charset)
    return sum(n ** length for length in range(min_len, max_len + 1))


# --- mutation mode -----------------------------------------------------------

def case_variations(word: str) -> set[str]:
    """Common case styles for a word."""
    variants = {
        word.lower(),
        word.upper(),
        word.capitalize(),
    }
    if word:
        variants.add(word[0].lower() + word[1:].upper())
    return variants


def leet_variations(word: str, max_results: int = 64) -> set[str]:
    """Leetspeak substitutions for a word, capped to avoid explosion."""
    options = [LEET_MAP.get(ch.lower(), [ch]) for ch in word]
    results: set[str] = set()
    for combo in itertools.product(*options):
        results.add("".join(combo))
        if len(results) >= max_results:
            break
    return results


def mutate(
    words: Iterable[str],
    *,
    use_case: bool,
    use_leet: bool,
    prefixes: list[str],
    suffixes: list[str],
    append_numbers: tuple[int, int] | None,
    years: tuple[int, int] | None,
) -> Iterator[str]:
    """Yield mutated variants of each base word.

    Mutations are layered: case -> leet -> affixes (prefix/suffix/number/year).
    Results are de-duplicated globally.
    """
    seen: set[str] = set()

    def emit(value: str) -> Iterator[str]:
        if value and value not in seen:
            seen.add(value)
            yield value

    affix_suffixes: list[str] = list(suffixes)
    if append_numbers:
        lo, hi = append_numbers
        affix_suffixes.extend(str(n) for n in range(lo, hi + 1))
    if years:
        lo, hi = years
        affix_suffixes.extend(str(y) for y in range(lo, hi + 1))

    for raw in words:
        raw = raw.strip()
        if not raw:
            continue

        bases: set[str] = {raw}
        if use_case:
            bases |= case_variations(raw)
        if use_leet:
            for b in list(bases):
                bases |= leet_variations(b)

        for base in bases:
            yield from emit(base)
            for pre in prefixes:
                yield from emit(pre + base)
            for suf in affix_suffixes:
                yield from emit(base + suf)
            for pre in prefixes:
                for suf in affix_suffixes:
                    yield from emit(pre + base + suf)


# --- io ----------------------------------------------------------------------

def read_words(path: str | None, inline: list[str]) -> list[str]:
    words: list[str] = list(inline)
    if path:
        if path == "-":
            words.extend(line.rstrip("\n") for line in sys.stdin)
        else:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                words.extend(line.rstrip("\n") for line in fh)
    return words


def parse_range(value: str) -> tuple[int, int]:
    """Parse 'a-b' or single 'a' into an inclusive (lo, hi) tuple."""
    if "-" in value:
        lo_s, hi_s = value.split("-", 1)
        lo, hi = int(lo_s), int(hi_s)
    else:
        lo = hi = int(value)
    if lo > hi:
        raise ValueError(f"invalid range '{value}': low > high")
    return lo, hi


def write_output(lines: Iterator[str], out_path: str | None, limit: int | None) -> int:
    written = 0
    fh = open(out_path, "w", encoding="utf-8") if out_path else sys.stdout
    try:
        for line in lines:
            fh.write(line + "\n")
            written += 1
            if limit is not None and written >= limit:
                break
    finally:
        if out_path:
            fh.close()
    return written


# --- cli ---------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wordlist_generator.py",
        description="Generate wordlists for authorized security testing.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "examples:\n"
            "  # all 1-4 char lowercase+digit combos\n"
            "  wordlist_generator.py brute -c alnum --min 1 --max 4 -o out.txt\n\n"
            "  # custom characters only\n"
            "  wordlist_generator.py brute --chars abc123 --min 2 --max 3\n\n"
            "  # mutate base words with case, leet, years and numbers\n"
            "  wordlist_generator.py mutate -w admin -w company --case --leet \\\n"
            "      --years 2018-2025 --append-numbers 0-99 --suffix '!' -o out.txt\n"
        ),
    )
    sub = parser.add_subparsers(dest="mode", required=True)

    # brute
    b = sub.add_parser("brute", help="brute-force charset combinations")
    b.add_argument(
        "-c", "--charset",
        help="comma-separated presets: " + ", ".join(CHARSET_PRESETS),
    )
    b.add_argument("--chars", help="explicit characters to include")
    b.add_argument("--min", type=int, default=1, help="minimum length (default 1)")
    b.add_argument("--max", type=int, default=4, help="maximum length (default 4)")
    b.add_argument("-o", "--output", help="output file (default stdout)")
    b.add_argument("--limit", type=int, help="stop after N words")
    b.add_argument(
        "--count", action="store_true",
        help="only print how many words would be generated",
    )

    # mutate
    m = sub.add_parser("mutate", help="mutate base words into a targeted list")
    m.add_argument("-w", "--word", action="append", default=[], dest="words",
                   help="base word (repeatable)")
    m.add_argument("-i", "--input", help="file with base words (one per line, '-' for stdin)")
    m.add_argument("--case", action="store_true", help="add case variations")
    m.add_argument("--leet", action="store_true", help="add leetspeak variations")
    m.add_argument("--prefix", action="append", default=[], dest="prefixes",
                   help="prefix to prepend (repeatable)")
    m.add_argument("--suffix", action="append", default=[], dest="suffixes",
                   help="suffix to append (repeatable)")
    m.add_argument("--append-numbers", help="append numbers in range, e.g. 0-99")
    m.add_argument("--years", help="append years in range, e.g. 1990-2025")
    m.add_argument("-o", "--output", help="output file (default stdout)")
    m.add_argument("--limit", type=int, help="stop after N words")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.mode == "brute":
            charset = build_charset(args.charset, args.chars)
            if not charset:
                parser.error("provide --charset and/or --chars")
            if args.count:
                total = count_brute_force(charset, args.min, args.max)
                print(total)
                return 0
            
            # --- ဒီကုဒ်အပိုင်းလေးကို အစားထိုး/ဖြည့်စွက်ပေးပါ ---
            # အကယ်၍ min နဲ့ max က စာလုံးအရေအတွက်အတိုင်း ဖြစ်နေရင် permutations အနေနဲ့ သုံးမယ်
            if args.chars and args.min == len(charset) and args.max == len(charset):
                # စာလုံးတွေကို နေရာချင်းပဲ လဲပေးမှာဖြစ်ပြီး ပွားမသွားစေရပါဘူး
                lines = ("".join(p) for p in itertools.permutations(charset))
            else:
                lines = brute_force(charset, args.min, args.max)
            # -----------------------------------------------
            
            written = write_output(lines, args.output, args.limit)
        else:  # mutate
            words = read_words(args.input, args.words)
            if not words:
                parser.error("provide at least one base word via --word or --input")
            append_numbers = parse_range(args.append_numbers) if args.append_numbers else None
            years = parse_range(args.years) if args.years else None
            lines = mutate(
                words,
                use_case=args.case,
                use_leet=args.leet,
                prefixes=args.prefixes,
                suffixes=args.suffixes,
                append_numbers=append_numbers,
                years=years,
            )
            written = write_output(lines, args.output, args.limit)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
        return 2

    if args.output:
        print(f"wrote {written} words to {args.output}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
