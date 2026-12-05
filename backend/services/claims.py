"""Pick the sentences most likely to contain checkable factual claims."""
import re

def _words(s): return s.split()

def extract_claims(text: str, max_claims: int = 3) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if len(_words(text)) <= 30:
        return [text] if text else []
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if 6 <= len(_words(s)) <= 45]
    def score(s):
        w = _words(s)
        caps = sum(1 for x in w[1:] if x[:1].isupper())
        nums = sum(1 for x in w if re.search(r"\d", x))
        return caps + 2 * nums + (1 if re.search(r"\b(said|says|announced|killed|died|won|banned|declared|confirmed)\b", s, re.I) else 0)
    best = sorted(range(len(sents)), key=lambda i: -score(sents[i]))[:max_claims]
    claims = [sents[i] for i in sorted(best)]
    return [" ".join(_words(c)[:30]) for c in claims] or [" ".join(_words(text)[:30])]

def headline_of(text: str) -> str:
    first = re.split(r"(?<=[.!?])\s+|\n", text.strip(), maxsplit=1)[0]
    return first[:180]
