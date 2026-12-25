"""GSTIN check digit. The 15th character is computed from the first 14, so most misreads can be caught."""
CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def check_char(first14):
    total = 0
    for i, c in enumerate(first14):
        p = CHARS.index(c) * (2 if i % 2 else 1)
        total += p // 36 + p % 36
    return CHARS[(36 - total % 36) % 36]


def is_valid(gstin):
    return len(gstin) == 15 and all(c in CHARS for c in gstin) and check_char(gstin[:14]) == gstin[14]
