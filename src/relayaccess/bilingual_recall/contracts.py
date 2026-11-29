from collections import Counter
from dataclasses import dataclass
from math import sqrt

@dataclass(frozen=True)
class Bag:
    weights: Counter
    norm: float

    @classmethod
    def from_tokens(cls, tokens):
        counts = Counter(tokens)
        return cls(counts,sqrt(sum(count**2 for count in counts.values())))

    def similarity(self, other):
        if self.norm == 0 or other.norm == 0:
            return 0.0
        dot = sum(weight * other.weights[key] for key,weight in self.weights.items())
        return min(1.0,dot/(self.norm*other.norm))

@dataclass(frozen=True)
class RecalledScript:
    article: str
    textual: float
    symptom: float
    covered: tuple[str,...]
    extra_checks: tuple[str,...]

    def compatible(self):
        return not self.extra_checks and bool(self.covered)
