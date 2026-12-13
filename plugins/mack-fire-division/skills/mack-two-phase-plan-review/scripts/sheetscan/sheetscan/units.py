"""Parse scale notes, dimension strings and pipe sizes. Plain functions, no PDF code."""
import re

QUOTES = {"’": "'", "‘": "'", "′": "'", "´": "'", "`": "'",
          "”": '"', "“": '"', "″": '"', "''": '"'}
VULGAR = {"½": " 1/2", "¼": " 1/4", "¾": " 3/4", "⅛": " 1/8",
          "⅜": " 3/8", "⅝": " 5/8", "⅞": " 7/8"}

# Standard drawing scales as model inches per paper inch.
ARCH = {"3/32": 128, "1/8": 96, "3/16": 64, "1/4": 48, "3/8": 32, "1/2": 24,
        "3/4": 16, "1": 12, "1 1/2": 8, "3": 4}
ENG = {f'1"={n}\'': n * 12 for n in (10, 20, 30, 40, 50, 60, 100)}
STANDARD_FACTORS = sorted(set(ARCH.values()) | set(ENG.values()))


def norm(s):
    for k, v in QUOTES.items():
        s = s.replace(k, v)
    for k, v in VULGAR.items():
        s = s.replace(k, v)
    s = s.replace("–", "-").replace("—", "-").replace(" ", " ")
    return re.sub(r"\s+", " ", s).strip()


def _num(s):
    """'1', '1/4', '1 1/2', '1-1/2' -> float."""
    s = s.strip().replace("-", " ")
    total = 0.0
    for part in s.split():
        if "/" in part:
            a, b = part.split("/")
            total += float(a) / float(b)
        else:
            total += float(part)
    return total


NTS_RE = re.compile(r"\b(N\.?\s?T\.?\s?S\.?|NOT\s+TO\s+SCALE)\b", re.I)
ASNOTED_RE = re.compile(r"\bAS\s+(NOTED|SHOWN|INDICATED)\b", re.I)
NUM = r"\d+(?:[ -]\d+/\d+)?|\d+/\d+"
# 1/4" = 1'-0"   1 1/2"=1'-0"   1" = 20'   1"=20'-0"
SCALE_RE = re.compile(
    rf"(?P<paper>{NUM})\s*\"\s*=\s*(?P<ft>\d+)\s*'\s*(?:-?\s*(?P<inch>{NUM})\s*\"?)?")
RATIO_RE = re.compile(r"(?<![\d/])1\s*:\s*(?P<n>\d{1,4})(?![\d:])")


def parse_scale(text):
    """Return dict(kind, factor, label) or None.

    factor = model inches per paper inch (1/4"=1'-0" -> 48). None for NTS / AS NOTED.
    """
    t = norm(text)
    m = SCALE_RE.search(t)
    if m:
        paper = _num(m.group("paper"))
        model = int(m.group("ft")) * 12 + (_num(m.group("inch")) if m.group("inch") else 0)
        if paper > 0 and model > 0:
            return {"kind": "scale", "factor": model / paper, "label": m.group(0).strip()}
    m = RATIO_RE.search(t)
    if m and re.search(r"SCALE", t, re.I):
        return {"kind": "ratio", "factor": float(m.group("n")), "label": m.group(0)}
    if NTS_RE.search(t):
        return {"kind": "nts", "factor": None, "label": "NTS"}
    if ASNOTED_RE.search(t) and re.search(r"SCALE", t, re.I):
        return {"kind": "as_noted", "factor": None, "label": "AS NOTED"}
    return None


def factor_label(f):
    for k, v in ARCH.items():
        if abs(v - f) < 1e-6:
            return f"{k}\" = 1'-0\""
    for k, v in ENG.items():
        if abs(v - f) < 1e-6:
            return k
    return f"1:{f:g}"


def nearest_standard(f, tol=0.02):
    best = min(STANDARD_FACTORS, key=lambda s: abs(s - f) / s)
    return best if abs(best - f) / best <= tol else None


# Dimension strings: 12'-6"  12' - 6 1/2"  0'-8"  12'  12'-0
DIM_RE = re.compile(
    rf"^(?P<ft>\d{{1,4}})\s*'\s*(?:-?\s*(?P<inch>{NUM})\s*\"?)?$")
DIM_NOISE = re.compile(r"(\+/-|±|\bTYP\.?\b|\bCLR\.?\b|\bMIN\.?\b|\bMAX\.?\b|\bEQ\.?\b|[()])", re.I)
NOT_DIM = re.compile(r"\b(A\.?F\.?F\.?|ABOVE|BELOW|ELEV|EL\.|HIGH|HT\.?|CEILING|CLG|T\.?O\.?|B\.?O\.?)\b", re.I)


def parse_dim(text):
    """Dimension string -> inches, or None. Feet mark required (keeps pipe sizes like 2" out)."""
    t = norm(text)
    if NOT_DIM.search(t):
        return None
    t = DIM_NOISE.sub(" ", t).strip()
    t = re.sub(r"\s+", " ", t)
    m = DIM_RE.match(t)
    if not m:
        return None
    inches = int(m.group("ft")) * 12 + (_num(m.group("inch")) if m.group("inch") else 0)
    return inches if inches > 0 else None


# Pipe sizes: 1"  1-1/4"  1 1/4"  2-1/2"Ø  Ø4"  1.25"   (optionally followed by a cut length)
SIZE_RE = re.compile(
    r"(?:Ø|⌀|DIA\.?\s*)?(?P<size>(?:\d{1,2}(?:[ -]\d/\d)?|\d/\d|\d\.\d{1,2}))\s*\"\s*(?:Ø|⌀|DIA\b|ø)?",
    re.I)
PIPE_SIZES = [0.5, 0.75, 1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12]


def parse_pipe_label(text):
    """'1-1/4"' or '1" 10'-6"' -> dict(size_in, cut_in or None). None if not a pipe label."""
    t = norm(text)
    cut = None
    m_len = re.search(rf"(\d{{1,3}})\s*'\s*-?\s*({NUM})?\s*\"?\s*$", t)
    head = t
    if m_len and m_len.start() > 0:
        cut = parse_dim(m_len.group(0))
        head = t[:m_len.start()].strip()
    head = head.strip()
    m = SIZE_RE.match(head)
    if not m:
        return None
    tail = head[m.end():].strip()
    if tail and not re.fullmatch(r"(SCH\.?\s*\d+|GRV|GRVD|THD|CPVC|BLK|GALV|STL|DRY|WET)(\s+\S+)*", tail, re.I):
        return None
    try:
        size = _num(m.group("size")) if "." not in m.group("size") else float(m.group("size"))
    except ValueError:
        return None
    if not any(abs(size - s) < 1e-6 for s in PIPE_SIZES):
        return None
    return {"size_in": size, "cut_in": cut}


def size_label(s):
    whole = int(s)
    frac = s - whole
    fr = {0.25: "1/4", 0.5: "1/2", 0.75: "3/4"}.get(round(frac, 2))
    if whole and fr:
        return f'{whole}-{fr}"'
    if fr:
        return f'{fr}"'
    return f'{whole}"'
