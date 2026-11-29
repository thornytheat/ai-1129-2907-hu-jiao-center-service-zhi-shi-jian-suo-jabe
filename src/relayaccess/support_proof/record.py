from collections import Counter
from .contracts import CallCitation

def select(selections, approved, quota=6):
    authorized = {entry['uid']:entry for entry in approved}
    excerpt_ids = set()
    result = []
    clarifiers = Counter()
    for decision in selections:
        uid = decision['result']['article']
        if uid not in authorized:
            continue
        if decision['state'] != '可以口播':
            clarifiers.update(decision['result']['missing'] or (decision['state'],))
            continue
        if uid in excerpt_ids:
            continue
        if len(result) == quota:
            continue
        excerpt = CallCitation.from_approved(authorized[uid],decision['reliability'])
        if not excerpt.matches(authorized[uid]):
            raise ValueError('口播引文校验失败')
        result.append(excerpt)
        excerpt_ids.add(uid)
    return result,clarifiers

def retrieval_labels(hits,relevance):
    gold = set(relevance)
    found = {hit.uid for hit in hits}
    if not gold:
        return {'recall':None,'missing':None,'state':'无已验正例'}
    return {'recall':len(gold & found)/len(gold),'missing':len(gold-found),'state':'已核对'}

def handoff_label(rows, hints):
    if rows:
        return '已有获准口播指引'
    if hints:
        return '证据不足，先向来电人补充确认'
    return '适用范围内无指引，建议转人工复核'

def next_step_list(reasons, limit=4):
    signals = []
    for text, count in sorted(reasons.items(),key=lambda pair:(-pair[1],pair[0]))[:limit]:
        if text in {'历史核验不足','转服务专员复核'}:
            action = f'{text}，交班时附上客户产品与故障时点'
        else:
            action = f'请确认客户侧是否出现{text}'
        signals.append({'key':text,'reason':action,'affected_articles':count})
    return signals
