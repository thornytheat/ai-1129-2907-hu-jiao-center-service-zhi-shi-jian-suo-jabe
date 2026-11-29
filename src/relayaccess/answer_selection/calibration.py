from bisect import bisect_right
from datetime import date
from .contracts import BOUNDARIES, RawScore, Resolution

def locate(value):
    if not 0<=value<=1:
        raise ValueError('标注相似分须在 0 和 1 之间')
    return bisect_right(BOUNDARIES,value)-1

def fit(history, when, plan):
    timely = date.fromisoformat(when[:10])
    buckets = [[0,0] for _ in BOUNDARIES[:-1]]
    observed = {}
    conflicts = set()
    for audit in history:
        if audit['plan'] != plan or date.fromisoformat(audit['reviewed']) >= timely:
            continue
        uid = audit['audit']
        passed = audit['accepted']
        if type(passed) is not bool:
            raise ValueError('抽查结论须为布尔值')
        position = locate(audit['signal'])
        result = (position,passed)
        if uid in observed and observed[uid] != result:
            conflicts.add(uid)
        observed[uid] = result
    for uid,(position,passed) in observed.items():
        if uid in conflicts:
            continue
        cell = buckets[position]
        cell[0] += int(passed)
        cell[1] += 1
    for hits,n in buckets:
        yield (hits+1)/(n+2),n

def choose(matches, calibrated):
    sorted_results = []
    for blob in matches:
        row = RawScore.read(blob)
        probability,count = calibrated[locate(row.pure)]
        if row.missing or not row.confirmations:
            detail = '待澄清症状'
        elif count < 4:
            detail = '历史核验不足'
        elif probability < .65:
            detail = '转服务专员复核'
        else:
            detail = '可以口播'
        sorted_results.append(Resolution(row,probability,count,detail))
    return sorted(sorted_results,key=lambda value:(value.state!='可以口播',-value.reliability,-value.result.pure,value.result.article))

def calibration_coverage(buckets):
    sizes = [total for _, total in buckets]
    return {
        'eligible':sum(size >= 4 for size in sizes),
        'review_total':sum(sizes),
        'unreviewed':sum(size == 0 for size in sizes),
    }
