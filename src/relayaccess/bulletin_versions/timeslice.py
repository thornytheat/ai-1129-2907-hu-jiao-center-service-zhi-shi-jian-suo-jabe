from collections import defaultdict, Counter
from .contracts import Bulletin, utc

def shelf(events, moment):
    at = utc(moment)
    candidates = defaultdict(list)
    reasons = Counter()
    for row in events:
        try:
            bulletin = Bulletin.parse(row)
        except (KeyError, ValueError, TypeError):
            reasons['格式错误'] += 1
            continue
        if not bulletin.may_replace(at):
            reasons['当前不可用'] += 1
            continue
        candidates[(bulletin.key,bulletin.origin)].append((bulletin,row))
    active = []
    for group in sorted(candidates):
        pairings = candidates[group]
        newest = max((edition.starts,edition.seq,edition.announced) for edition,_ in pairings)
        matches = [(edition,row) for edition,row in pairings if (edition.starts,edition.seq,edition.announced)==newest]
        edition, record = matches[0]
        if any(other!=record for _,other in matches):
            reasons['版本冲突'] += 1
        elif edition.action == 'withdraw' or (edition.stops is not None and edition.stops <= at):
            reasons['取消通告'] += 1
        else:
            active.append(record)
    return active, reasons

def provenance(rows):
    return [(row['key'], row['cohort'], row['seq']) for row in rows]

def snapshot_digest(rows, at):
    from hashlib import sha256
    from json import dumps

    stamps = []
    for entry in rows:
        excerpt = entry.get('script') or ''
        stamps.append({
            'series': entry['key'],
            'cohort': entry['cohort'],
            'revision': entry['seq'],
            'approval': entry['announce'],
            'effect': entry['effective'],
            'digest': sha256(excerpt.encode('utf-8')).hexdigest(),
        })
    payload = dumps({'snapshot':at,'bulletins':stamps},sort_keys=True,ensure_ascii=False)
    return sha256(payload.encode('utf-8')).hexdigest()
