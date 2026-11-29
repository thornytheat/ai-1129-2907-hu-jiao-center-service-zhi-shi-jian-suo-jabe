from dataclasses import dataclass
from datetime import datetime, timezone

def utc(raw):
    stamp = datetime.fromisoformat(raw)
    if stamp.utcoffset() is None:
        raise ValueError('知识时点缺少时区')
    return stamp.astimezone(timezone.utc)

@dataclass(frozen=True)
class Bulletin:
    key: str
    seq: int
    announced: datetime
    starts: datetime
    stops: datetime | None
    action: str
    origin: str

    @classmethod
    def parse(cls, row):
        seq = row['seq']
        begin = utc(row['effective'])
        until = utc(row['expires']) if row.get('expires') else None
        action = row.get('action','approve')
        if type(seq) is not int or seq < 1 or action not in ('approve','withdraw','prepare'):
            raise ValueError('发布动作或版本号错误')
        if until is not None and until <= begin:
            raise ValueError('知识有效期错误')
        return cls(row['key'],seq,utc(row['announce']),begin,until,action,row['cohort'])

    def may_replace(self, at):
        return self.announced <= at and self.starts <= at and self.action != 'prepare'
