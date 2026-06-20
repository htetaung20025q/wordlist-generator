# Wordlist Generator

A flexible, memory-efficient command-line wordlist generator for authorized security testing -- password audits, fuzzing, and CTFs.

---

## Features

| Feature | Description |
|---|---|
| **Brute-Force Mode** | Generate every combination from a character set within a length range |
| **Permutation Mode** | Shuffle characters into every unique arrangement -- no duplicates (see below) |
| **Mutation Mode** | Build targeted wordlists by mutating base words with case, leetspeak, affixes, numbers, and years |
| **Streaming Output** | Lines are written one at a time, so even massive wordlists never need to fit in memory |
| **Preset & Custom Charsets** | Choose from built-in presets (`lower`, `upper`, `digits`, `alpha`, `alnum`, `symbols`, `all`) or supply your own characters |

---

## Installation

No external dependencies are required -- only Python 3.9+.

```bash
git clone https://github.com/<your-username>/wordlist-generator.git
cd wordlist-generator
chmod +x wordlist_generator.py
```

---

## Quick Start

```bash
# All 1-4 character lowercase + digit combinations
python wordlist_generator.py brute -c alnum --min 1 --max 4 -o out.txt

# Mutate base words with case, leet, years, and numbers
python wordlist_generator.py mutate -w admin -w company --case --leet \
    --years 2018-2025 --append-numbers 0-99 --suffix '!' -o out.txt
```

---

## Permutation Mode

> **Highlight feature** -- When `--min` and `--max` both equal the length of the supplied character string, the generator switches to **permutation mode** automatically. Instead of producing `n^n` combinations (with repeated characters), it produces `n!` **unique arrangements** where every character appears exactly once.

### How It Works

In standard brute-force mode, every position can hold any character from the set, so characters **can repeat**:

```
charset: abc   length: 3
brute-force produces 3^3 = 27 combinations
  aaa, aab, aac, aba, abb, abc, ...
```

In permutation mode, each character is used **exactly once** per word -- like shuffling a deck of cards:

```
charset: abc   --min 3 --max 3
permutation mode produces 3! = 6 arrangements
  abc, acb, bac, bca, cab, cba
```

### Example

Suppose you know a Wi-Fi password is some arrangement of `eihn3725` (8 characters). Instead of testing `8^8 = 16,777,216` brute-force combinations, permutation mode generates only `8! = 40,320` candidates -- a **416x reduction**:

```bash
python wordlist_generator.py brute --chars "eihn3725" --min 8 --max 8 -o wifi_candidates.txt
```

Every output line contains each character from `eihn3725` exactly once, in a different order:

```
eihn3725
eihn3752
eihn3275
eihn3257
...
```

### When Does It Activate?

Permutation mode activates when **all three** conditions are met:

1. Characters are supplied via `--chars` (not a preset)
2. `--min` equals the length of the character string
3. `--max` equals the length of the character string

If any condition is not met, the tool falls back to standard brute-force (with repetition).

---

## Usage Reference

### `brute` -- Brute-Force / Permutation Mode

```
python wordlist_generator.py brute [OPTIONS]
```

| Option | Description | Default |
|---|---|---|
| `-c`, `--charset` | Comma-separated preset names (`lower`, `upper`, `digits`, `alpha`, `alnum`, `symbols`, `all`) | -- |
| `--chars` | Explicit characters to include | -- |
| `--min` | Minimum word length | `1` |
| `--max` | Maximum word length | `4` |
| `-o`, `--output` | Output file path (default: stdout) | stdout |
| `--limit` | Stop after N words | -- |
| `--count` | Print the total count without generating | -- |

> At least one of `--charset` or `--chars` is required. They can be combined.

### `mutate` -- Mutation Mode

```
python wordlist_generator.py mutate [OPTIONS]
```

| Option | Description | Default |
|---|---|---|
| `-w`, `--word` | Base word (repeatable) | -- |
| `-i`, `--input` | File with base words, one per line (`-` for stdin) | -- |
| `--case` | Add case variations (lower, upper, capitalized, inverted) | off |
| `--leet` | Add leetspeak substitutions (`a->@/4`, `e->3`, `s->$`, ...) | off |
| `--prefix` | Prefix to prepend (repeatable) | -- |
| `--suffix` | Suffix to append (repeatable) | -- |
| `--append-numbers` | Append numbers in range, e.g. `0-99` | -- |
| `--years` | Append years in range, e.g. `1990-2025` | -- |
| `-o`, `--output` | Output file path (default: stdout) | stdout |
| `--limit` | Stop after N words | -- |

> At least one base word is required via `--word` or `--input`.

---

## Charset Presets

| Preset | Characters |
|---|---|
| `lower` | `abcdefghijklmnopqrstuvwxyz` |
| `upper` | `ABCDEFGHIJKLMNOPQRSTUVWXYZ` |
| `digits` | `0123456789` |
| `alpha` | `a-zA-Z` |
| `alnum` | `a-zA-Z0-9` |
| `symbols` | `!@#$%^&*()-_=+` |
| `all` | `alnum` + `symbols` |

---

## Leetspeak Map

The following substitutions are applied when `--leet` is enabled:

| Letter | Replacements |
|---|---|
| a | `a`, `@`, `4` |
| e | `e`, `3` |
| i | `i`, `1`, `!` |
| o | `o`, `0` |
| s | `s`, `$`, `5` |
| t | `t`, `7` |
| l | `l`, `1` |
| b | `b`, `8` |
| g | `g`, `9` |

---

## More Examples

```bash
# Count how many combinations (without generating them)
python wordlist_generator.py brute -c lower --min 1 --max 5 --count

# Custom symbols, length 2-3
python wordlist_generator.py brute --chars "abc123!@" --min 2 --max 3

# Permutations of a PIN
python wordlist_generator.py brute --chars "123456789" --min 9 --max 9 -o pin_perms.txt

# Mutate words from a file
python wordlist_generator.py mutate -i base_words.txt --case --leet --suffix '!' --suffix '123' -o mutated.txt

# Pipe base words from another command
echo -e "admin\nroot\nuser" | python wordlist_generator.py mutate -i - --case --leet -o piped.txt
```

---

## Responsible Use

This tool is intended **only** for authorized security testing -- systems you own or have explicit written permission to test. Unauthorized use against any system is illegal and unethical.

---

## License

This project is released under the [MIT License](LICENSE).
