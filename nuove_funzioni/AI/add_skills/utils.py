from typing import Optional

def _norm(s: Optional[str]) -> str:
    return (s or "").strip()

def _same_ci(a: Optional[str], b: Optional[str]) -> bool:
    return _norm(a).casefold() == _norm(b).casefold()

def _listify(x):
    if x is None:
        return []
    if isinstance(x, list):
        return x
    return [x]