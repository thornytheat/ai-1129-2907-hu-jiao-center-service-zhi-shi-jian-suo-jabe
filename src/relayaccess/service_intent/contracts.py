from dataclasses import dataclass
from datetime import datetime, timezone
from unicodedata import normalize

@dataclass(frozen=True)
class Ticket:
    call: str
    market: str
    subscription: str
    channel: str
    audience: str
    timestamp: str
    locale: str

    @classmethod
    def read(cls, raw):
        timestamp = datetime.fromisoformat(raw['at'])
        if timestamp.utcoffset() is None:
            raise ValueError('来电须包含时区')
        speech = raw['speech'].strip()
        if not 1 <= len(speech) <= 300:
            raise ValueError('来电笔记须介于 1 至 300 字')
        fields = [raw.get(field) for field in ('market','plan','channel','audience','locale')]
        if any(not isinstance(value,str) or not value.strip() for value in fields):
            raise ValueError('来电上下文不完整')
        tz = timestamp.astimezone(timezone.utc).isoformat()
        return cls(speech,*fields[:4],tz,fields[4])

def canonical(wording):
    return ' '.join(normalize('NFKC',wording).casefold().split())
