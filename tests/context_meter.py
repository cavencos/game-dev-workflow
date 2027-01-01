"""Offline byte limits for every run. Exact ordinary o200k_base BPE for release runs.

No input text is uploaded. Only --release may download the fixed public vocabulary
if GAME_DEV_O200K has not supplied a local file. See openai/tiktoken,
tiktoken_ext/openai_public.py, for the vocabulary checksum and split rules.
"""
import base64
from functools import lru_cache
import hashlib
import os
from pathlib import Path
import re
import unicodedata
import urllib.request

URL = "https://openaipublic.blob.core.windows.net/encodings/o200k_base.tiktoken"
SHA = "446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d"
EXACT = bool(os.environ.get("GAME_DEV_O200K")) or os.environ.get("GAME_DEV_RELEASE_CHECK") == "1"


@lru_cache(maxsize=1)
def vocabulary():
    local = os.environ.get("GAME_DEV_O200K")
    if local:
        data = Path(local).read_bytes()
    elif os.environ.get("GAME_DEV_RELEASE_CHECK") == "1":
        with urllib.request.urlopen(URL, timeout=30) as response:
            data = response.read(4_000_000)
    else:
        raise RuntimeError("Supply GAME_DEV_O200K or run the explicit release check")
    if hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError("Unexpected o200k_base data")
    return {base64.b64decode(token): int(rank) for token, rank in
            (line.split() for line in data.splitlines())}


# One marker per Unicode code point. This lets stdlib re partition original text
# by Unicode properties, including uncased letters and marks, without a package.
@lru_cache(maxsize=4096)
def symbol(c):
    if c in " \n\r/'":
        return c
    kind = unicodedata.category(c)
    if kind in ("Lu", "Lt"):
        return "U"
    if kind == "Ll":
        return "l"
    if kind in ("Lm", "Lo"):
        return "A"
    if kind[0] == "M":
        return "M"
    if kind[0] == "N":
        return "N"
    return ("w" if c.isspace() and c not in "\x1c\x1d\x1e\x1f" else ".")


PART = re.compile(r"[^\r\nUlAN]?[UAM]*[lAM]+|[^\r\nUlAN]?[UAM]+[lAM]*|N{1,3}|"
                  r" ?[^ \r\nwUlAN]+[\r\n/]*|[ \r\nw]*[\r\n]+|[ \r\nw]+(?![^ \r\nw])|[ \r\nw]+")
SUFFIX = re.compile(r"'(?:s|t|re|ve|m|ll|d)", re.I)


@lru_cache(maxsize=8192)
def count_piece(word):
    ranks = vocabulary()
    if word in ranks:
        return 1
    pieces = [word[i:i+1] for i in range(len(word))]
    while len(pieces) > 1:
        rank, i = min((ranks.get(a+b, 200000), i) for i, (a, b) in
                      enumerate(zip(pieces, pieces[1:])))
        if rank == 200000:
            break
        pieces[i:i+2] = [pieces[i]+pieces[i+1]]
    return len(pieces)


def tokens(text):
    symbols = "".join(map(symbol, text))
    total = pos = 0
    while pos < len(symbols):
        end = PART.match(symbols, pos).end()
        if symbols[end-1] in "UlAM":
            suffix = SUFFIX.match(text, end)
            if suffix:
                end = suffix.end()
        total += count_piece(text[pos:end].encode("utf-8"))
        pos = end
    return total


def budget(case, label, text, max_bytes, max_tokens):
    text = text.replace("\r\n", "\n")
    case.assertTrue(text.strip(), label)
    case.assertLessEqual(len(text.encode("utf-8")), max_bytes, label+" UTF-8 bytes")
    if EXACT:
        value = tokens(text)
        case.assertLessEqual(value, max_tokens, label+" o200k_base tokens")
        print("o200k_base", label, value, "/", max_tokens)
