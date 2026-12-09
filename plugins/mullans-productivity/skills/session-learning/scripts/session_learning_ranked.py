"""Local retrieval preview over the existing read-only lesson catalog."""
from collections import Counter
from itertools import zip_longest
import math
import re

COMMON = set("""
a an and are as at be before both by can do each for from has have how in is it its me of on only
or our please should that the their them then this to use was we were what when where while will
with would you your fix make change add update keep task
""".split())
TASK_BREAK = re.compile(r";|\n|\b(?:separately|additionally|meanwhile|finally)\b", re.I)
DISPLAY_ACTIONS = {"change", "document", "format", "move", "rename", "revise", "tweak", "update"}
DISPLAY_TARGETS = {"badge", "chart", "color", "column", "copy", "dashboard", "font", "heading",
                   "icon", "label", "legend", "punctuation", "text", "title", "tooltip"}
MAX_QUERY_TERMS = 128
MAX_QUERY_CHARACTERS = 8192
MAX_TASK_SEGMENTS = 8
LEXICAL_MIN = 3.5


def terms(value):
    words = re.findall(r"[^\W_]+", value.casefold())
    return [word[:-1] if len(word) > 4 and word.endswith("s") else word
            for word in words if len(word) > 1 and word not in COMMON]


def ranks(scores):
    return {score: index for index, score in enumerate(sorted(set(scores.values()), reverse=True), 1)}


class Preview:
    def __init__(self, active, raw_text, mode):
        self.mode = mode
        self.protected = set()
        self.lexical = {}
        self.steps = {}
        self.lengths = {}
        frequency = Counter()
        for lesson in active:
            key = self.identity(lesson)
            words = Counter()
            length = 0
            for field, weight in (("title", 2), ("statement", 1), ("triggers", 2), ("safe_path", 1)):
                raw = lesson.get(field, "")
                tokens = terms(" ".join(raw) if isinstance(raw, list) else raw)
                length += len(tokens)
                for word in tokens:
                    words[word] += weight
            self.lexical[key] = words
            self.steps[key] = set(terms(" ".join(lesson.get("safe_path", []))))
            self.lengths[key] = length
            frequency.update(words.keys())
        average = max(1, sum(self.lengths.values()) / max(1, len(active)))
        self.normalizers = {key: 1.2 * (.25 + .75 * length / average)
                            for key, length in self.lengths.items()}
        self.idf = {word: math.log1p((max(3, len(active)) - count + .5) / (count + .5))
                    for word, count in frequency.items()}
        parts = [part.strip(" ,.:;") for part in TASK_BREAK.split(raw_text[:MAX_QUERY_CHARACTERS], maxsplit=MAX_TASK_SEGMENTS - 1)]
        self.segments = [self.query(part) for part in parts if part]

    @staticmethod
    def identity(lesson):
        return lesson["authority"], lesson["id"]

    def query(self, text):
        raw = re.findall(r"[^\W_]+", text.casefold())
        display = bool(set(raw[:4]) & DISPLAY_ACTIONS and set(raw) & DISPLAY_TARGETS)
        query = sorted(set(terms(text)[:MAX_QUERY_TERMS]))
        lexical, steps = {}, {}
        if not display:
            known = [(word, self.idf[word]) for word in query if word in self.idf]
            for key, weights in self.lexical.items():
                matches = [(word, idf) for word, idf in known if word in weights]
                if len(matches) < 2:
                    continue
                score = sum(idf * weights[word] * 2.2 / (weights[word] + self.normalizers[key])
                            for word, idf in matches)
                if score >= LEXICAL_MIN:
                    lexical[key] = score
                    support = sum(idf for word, idf in matches if word in self.steps[key])
                    if support:
                        steps[key] = support
        return lexical, steps

    def score(self, lesson, legacy, *, direct):
        key = self.identity(lesson)
        if direct:
            self.protected.add(key)
            return legacy
        lexical = max((scores.get(key, 0) for scores, _ in self.segments), default=0)
        return 0 if not lexical else 25 + min(20, int(lexical))

    def order(self, scored):
        if self.mode != "fusion":
            return scored
        keyed = {self.identity(lesson): (score, lesson) for score, lesson in scored}
        strong = [key for key in keyed if key in self.protected]
        per_task = []
        for lexical, steps in self.segments:
            eligible = {key: score for key, score in lexical.items() if key in keyed and key not in self.protected}
            step_scores = {key: value for key, value in steps.items() if key in eligible}
            lexical_ranks = ranks(eligible)
            step_ranks = ranks(step_scores)

            def fusion_score(key):
                value = 2 / (10 + lexical_ranks[eligible[key]])
                if key in step_scores:
                    value += 1 / (10 + step_ranks[step_scores[key]])
                return value

            per_task.append(sorted(eligible, key=lambda key: (-fusion_score(key), key)))
        ordered = dict.fromkeys(strong)
        for group in zip_longest(*per_task):
            ordered.update((key, None) for key in group if key is not None)
        return [keyed[key] for key in ordered]
