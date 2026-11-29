import re
from math import fsum
from ..service_intent.contracts import canonical
from .contracts import Bag, RecalledScript

TOKENS = re.compile(r'[a-z0-9]+|[\u3400-\u9fff]+')

def shingles(text):
    for token in TOKENS.findall(canonical(text)):
        if token.isascii():
            yield 'latin:'+token
            if len(token)>2:
                yield from ('lat3:'+token[i:i+3] for i in range(len(token)-2))
        else:
            yield from ('han:'+char for char in token)
            yield from ('han2:'+a+b for a,b in zip(token,token[1:]))

def recall(text, symptoms, candidates):
    active = set(symptoms)
    query = Bag.from_tokens(shingles(text))
    result = []
    for candidate in candidates:
        tags = set(candidate['concepts'])
        found = tags & active
        required = set(candidate.get('confirm_before_reading',[]))
        missing = required-active
        wording = [candidate['title'],*candidate.get('examples',[])]
        channel = max(query.similarity(Bag.from_tokens(shingles(text))) for text in wording)
        overlap = len(found) / len(tags|active) if tags|active else 0.0
        if channel or overlap:
            result.append(RecalledScript(candidate['uid'],channel,overlap,tuple(sorted(found)),tuple(sorted(missing))))
    return sorted(result,key=lambda row:(-fsum((row.symptom,row.textual)),row.article))

def full_match_count(hits):
    return sum(hit.compatible() for hit in hits)

def channel_breakdown(hits):
    counter = {'两路同中':0,'只中词形':0,'只中症状':0,'需再确认':0}
    for item in hits:
        if item.textual and item.symptom:
            counter['两路同中'] += 1
        elif item.textual:
            counter['只中词形'] += 1
        else:
            counter['只中症状'] += 1
        if item.extra_checks:
            counter['需再确认'] += 1
    if counter['两路同中']+counter['只中词形']+counter['只中症状'] != len(hits):
        raise ValueError('召回渠道对账失败')
    return counter
