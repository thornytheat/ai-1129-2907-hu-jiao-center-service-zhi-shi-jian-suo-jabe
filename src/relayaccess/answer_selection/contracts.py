from dataclasses import dataclass
from math import isfinite

BOUNDARIES = (0,.25,.5,.7,1.000001)

@dataclass(frozen=True)
class RawScore:
    article: str
    wording: float
    concept: float
    confirmations: tuple[str,...]
    missing: tuple[str,...]

    @classmethod
    def read(cls, row):
        wording,concept = row['textual'],row['symptom']
        if any(not isfinite(x) or not 0<=x<=1 for x in (wording,concept)):
            raise ValueError('召回信号超出量程')
        return cls(row['article'], wording, concept, tuple(row['covered']), tuple(row['extra_checks']))

    @property
    def pure(self):
        return (.60*self.concept+.40*self.wording) * (0.35 if self.missing else 1)

@dataclass(frozen=True)
class Resolution:
    result: RawScore
    reliability: float
    calibration_size: int
    state: str
