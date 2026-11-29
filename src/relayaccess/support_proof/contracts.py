from dataclasses import dataclass
from hashlib import sha256

@dataclass(frozen=True)
class CallCitation:
    uid: str
    title: str
    quote: str
    effective: str
    seq: int
    fingerprint: str
    confidence: float

    @classmethod
    def from_approved(cls, entry, score):
        excerpt = entry['script']
        if entry['ready_for_call'] is not True or not excerpt.strip():
            raise ValueError('通告尚不能口播')
        digest = sha256(excerpt.encode()).hexdigest()
        return cls(entry['uid'],entry['title'],excerpt,entry['effective'],entry['seq'],digest,score)

    def matches(self, approved):
        return (
            self.uid == approved['uid'] and self.seq == approved['seq']
            and self.effective == approved['effective']
            and self.fingerprint == sha256(approved['script'].encode()).hexdigest()
            and self.quote == approved['script']
        )
