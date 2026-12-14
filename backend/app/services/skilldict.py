"""Skill dictionary and boundary-safe matching.

The regex below is the important part: "\\b" is wrong for skills such as C++,
C#, .NET and Node.js, so we require that an alias is not glued to a letter,
digit or one of +#&- on either side, and not followed by a dotted suffix
(so "Node.js" in prose does not become "Node.js.js", while "Node.js." at the
end of a sentence still matches).
"""
import re
from functools import lru_cache

from seed.skills_seed import SKILLS


def alias_pattern(alias: str) -> re.Pattern:
    return re.compile(
        r"(?<![A-Za-z0-9+#&\-])" + re.escape(alias)
        + r"(?![A-Za-z0-9+#&\-]|\.[A-Za-z0-9])",
        0 if len(alias) <= 2 else re.I,
    )


class SkillEntry:
    __slots__ = ("name", "category", "aliases", "related", "pattern")

    def __init__(self, name: str, category: str, aliases: list[str], related: list[str]):
        self.name = name
        self.category = category
        self.aliases = aliases
        self.related = related
        self.pattern = alias_pattern(name)

    def to_dict(self) -> dict:
        return {"name": self.name, "category": self.category,
                "aliases": self.aliases, "related": self.related}


@lru_cache(maxsize=1)
def dictionary() -> dict[str, SkillEntry]:
    return {s["name"]: SkillEntry(s["name"], s["category"], s["aliases"], s["related"])
            for s in SKILLS}


@lru_cache(maxsize=1)
def alias_map() -> list[tuple[re.Pattern, str]]:
    """(pattern, canonical name) for names and aliases, longest alias first."""
    pairs: list[tuple[str, str]] = []
    for entry in dictionary().values():
        pairs.append((entry.name, entry.name))
        for alias in entry.aliases:
            pairs.append((alias, entry.name))
    pairs.sort(key=lambda p: len(p[0]), reverse=True)
    return [(alias_pattern(a), n) for a, n in pairs]


def canonical(name: str) -> str:
    """Map an alias or odd casing onto the dictionary name; else return input."""
    lookup = {e.name.lower(): e.name for e in dictionary().values()}
    for entry in dictionary().values():
        lookup[entry.name.lower()] = entry.name
        for alias in entry.aliases:
            lookup[alias.lower()] = entry.name
    return lookup.get(name.strip().lower(), name.strip())


def extract(text: str) -> list[str]:
    """Canonical skills found in text, in first-appearance order."""
    found: list[tuple[int, str]] = []
    seen: set[str] = set()
    for pattern, name in alias_map():
        if name in seen:
            continue
        match = pattern.search(text)
        if match:
            seen.add(name)
            found.append((match.start(), name))
    return [name for _, name in sorted(found)]


def extract_with_spans(text: str) -> list[tuple[str, int]]:
    spans = []
    for pattern, name in alias_map():
        for match in pattern.finditer(text):
            spans.append((name, match.start()))
            break
    return spans


def related_skills(names: list[str]) -> set[str]:
    out: set[str] = set()
    for name in names:
        entry = dictionary().get(canonical(name))
        if entry:
            out.update(canonical(r) for r in entry.related)
    return out


def normalize_list(names: list[str]) -> list[str]:
    out, seen = [], set()
    for name in names:
        key = canonical(name)
        if key and key.lower() not in seen:
            seen.add(key.lower())
            out.append(key)
    return out
