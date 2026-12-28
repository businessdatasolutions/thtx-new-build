"""Zoekt zinnen die gelijk zijn aan die van een ander. Gebruik: python3 hulp/overlap.py uit _check/bron"""
import re
import sys
from pathlib import Path


def _woorden(tekst: str) -> list[str]:
    return re.findall(r"\w+", tekst.lower())


def gelijke_zinnen(a: str, b: str, n: int = 8) -> list[str]:
    """Reeksen van minstens n gelijke woorden, zo lang mogelijk."""
    wa, wb = _woorden(a), _woorden(b)
    in_b = {tuple(wb[i:i + n]) for i in range(len(wb) - n + 1)}
    uit, i = [], 0
    while i <= len(wa) - n:
        if tuple(wa[i:i + n]) not in in_b:
            i += 1
            continue
        eind = i + n
        while eind < len(wa) and tuple(wa[eind - n + 1:eind + 1]) in in_b:
            eind += 1
        uit.append(" ".join(wa[i:eind]))
        i = eind
    return uit


def _tekst(pad: Path) -> str:
    bron = re.sub(r"<(script|style)\b.*?</\1>", " ", pad.read_text(errors="ignore"), flags=re.S | re.I)
    return re.sub(r"<[^>]+>", " ", bron)


if __name__ == "__main__":
    eigen, bron = Path(sys.argv[1]), [b for b in Path(sys.argv[2]).iterdir() if b.is_file()]
    if not bron:
        raise SystemExit(f"Geen bronteksten in {sys.argv[2]}")
    treffers = [f"{e} = {b.name}: {z}" for e in sorted(eigen.rglob("*.html")) for b in bron for z in gelijke_zinnen(_tekst(e), _tekst(b))]
    print("\n".join(treffers) or f"Geen gelijke zinnen ({len(bron)} bronnen)")
    sys.exit(bool(treffers))
