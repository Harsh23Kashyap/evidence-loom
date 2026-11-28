"""Deterministic review units and evidence features; no annotation inputs."""

from dataclasses import dataclass
import math
import re

MODELS = (
    "gpt-3.5-turbo-0613",
    "gpt-4-0613",
    "llama-2-13b-chat",
    "llama-2-70b-chat",
    "llama-2-7b-chat",
    "mistral-7B-instruct",
)
STOPWORDS = frozenset(
    """a about above after again against all am an and any are as at be because been before being below between both but by can could did do does doing down during each few for from further had has have having he her here hers herself him himself his how i if in into is it its itself just me more most my myself no nor not of off on once only or other our ours ourselves out over own same she should so some such than that the their theirs them themselves then there these they this those through to too under until up very was we were what when where which while who whom why will with would you your yours yourself yourselves""".split()
)
WORD = re.compile(r"\w+", re.UNICODE)
NUMBER = re.compile(r"\d+(?:[.,]\d+)*%?")
PASSAGE = re.compile(r"(?im)^\s*passage\s+([0-9]+)\s*:")
EVIDENCE_NAMES = (
    "context_novelty",
    "best_passage_novelty",
    "char_distance",
    "number_novelty",
    "relative_position",
    "log_content_tokens",
)
VARIATION_NAMES = ("nearest_disagreement", "mean_disagreement", "unsupported_agreement")


@dataclass(frozen=True)
class Unit:
    start: int
    end: int
    text: str


def units(text):
    if not isinstance(text, str):
        raise TypeError("Response text must be a string")
    boundaries = []
    for i, ch in enumerate(text):
        if ch in "\r\n" or (
            ch in ".!?" and i + 1 < len(text) and text[i + 1].isspace()
        ):
            if (
                ch == "."
                and i > 0
                and text[i - 1].isdigit()
                and i + 1 < len(text)
                and text[i + 1].isdigit()
            ):
                continue
            boundaries.append(i + 1)
    if not boundaries or boundaries[-1] != len(text):
        boundaries.append(len(text))
    result = []
    start = 0
    for end in boundaries:
        a, b = start, end
        while a < b and text[a].isspace():
            a += 1
        while b > a and text[b - 1].isspace():
            b -= 1
        if a < b:
            result.append(Unit(a, b, text[a:b]))
        start = end
    return result


def passages(raw):
    matches = list(PASSAGE.finditer(raw))
    if [int(m.group(1)) for m in matches] != [1, 2, 3]:
        raise ValueError("Expected exactly three ordered passage markers")
    if raw[: matches[0].start()].strip():
        raise ValueError("Unparsed text before the first passage")
    result = [
        raw[m.end() : matches[i + 1].start() if i + 1 < 3 else len(raw)].strip()
        for i, m in enumerate(matches)
    ]
    if not all(result):
        raise ValueError("Empty source passage")
    return result


def words(text):
    return frozenset(w for w in WORD.findall(text.casefold()) if w not in STOPWORDS)


def trigrams(text):
    normalized = " " + " ".join(text.casefold().split()) + " "
    return frozenset(normalized[i : i + 3] for i in range(max(0, len(normalized) - 2)))


def numbers(text):
    return frozenset(m.group().replace(",", "") for m in NUMBER.finditer(text))


def jaccard(a, b):
    return len(a & b) / len(a | b) if a or b else 0.0


def cosine(a, b):
    return len(a & b) / math.sqrt(len(a) * len(b)) if a and b else 0.0


def feature_group(source_passages, answers):
    """Answers are (model name, text) pairs for one source, in fixed order."""
    if (
        len(source_passages) != 3
        or len(answers) != 6
        or {m for m, _ in answers} != set(MODELS)
    ):
        raise ValueError("Require one answer from each of the six generators")
    parsed = [units(text) for _, text in answers]
    unit_words = [[words(u.text) for u in group] for group in parsed]
    pwords = [words(p) for p in source_passages]
    pgrams = [trigrams(p) for p in source_passages]
    all_words = frozenset().union(*pwords)
    all_numbers = frozenset().union(*(numbers(p) for p in source_passages))
    rows = []
    for a, (model, _) in enumerate(answers):
        for j, unit in enumerate(parsed[a]):
            w = unit_words[a][j]
            novelty = len(w - all_words) / len(w) if w else 0.0
            best_coverage = max((len(w & p) / len(w) if w else 1.0) for p in pwords)
            grams = trigrams(unit.text)
            char_distance = 1 - max(cosine(grams, p) for p in pgrams) if grams else 0.0
            ns = numbers(unit.text)
            missing_numbers = len(ns - all_numbers) / len(ns) if ns else 0.0
            best_other = [
                max((jaccard(w, v) for v in unit_words[b]), default=0.0)
                for b in range(6)
                if b != a
            ]
            maximum = max(best_other)
            evidence = [
                novelty,
                1 - best_coverage,
                char_distance,
                missing_numbers,
                (j + 0.5) / len(parsed[a]),
                math.log1p(len(w)),
            ]
            variation = [1 - maximum, 1 - sum(best_other) / 5, novelty * maximum]
            one_hot = [float(model == m) for m in MODELS]
            rows.append(
                {
                    "answer_index": a,
                    "unit_index": j,
                    "start": unit.start,
                    "end": unit.end,
                    "evidence": evidence,
                    "variation": variation,
                    "model": one_hot,
                }
            )
    return rows
