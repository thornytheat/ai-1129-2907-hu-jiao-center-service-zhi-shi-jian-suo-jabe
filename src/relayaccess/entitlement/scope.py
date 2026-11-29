from collections import Counter
from .contracts import Rule, SCOPE_MAP

def eligibility(document, ticket):
    try:
        requirements = [Rule.read(field,document['scope']) for field,_ in SCOPE_MAP]
    except (TypeError, ValueError, KeyError):
        return ('bad_definition',)
    vetoes = []
    for rule,(_,attribute) in zip(requirements,SCOPE_MAP):
        if not rule.accepts(ticket.get(attribute)):
            vetoes.append(attribute)
    return tuple(vetoes)

def trim(bulletins, ticket, exclusions):
    safe = []
    denied = Counter()
    for bulletin in bulletins:
        reasons = eligibility(bulletin,ticket)
        if reasons:
            denied.update(reasons)
            continue
        if set(bulletin.get('negative_concepts',())) & set(exclusions):
            denied['negated'] += 1
            continue
        script = bulletin.get('script')
        if bulletin.get('ready_for_call') is not True or not isinstance(script,str) or not script.strip():
            denied['unapproved_script'] += 1
            continue
        uid = f"{bulletin['key']}@{bulletin['cohort']}#{bulletin['seq']}"
        safe.append(bulletin|{'uid':uid})
    return sorted(safe,key=lambda row:row['uid']), denied

def ticket_dimensions(ticket):
    eligible_keys = ('market','subscription','channel','audience')
    return {key:ticket[key] for key in eligible_keys}

def evidence_surface(approved, ticket):
    source = {}
    for item in approved:
        if eligibility(item, ticket):
            raise ValueError('候选的客户范围无法复核')
        uid = item['uid']
        if uid in source:
            raise ValueError('相同通告被授权两次')
        reasons = {}
        for dimension, attribute in SCOPE_MAP:
            rule = Rule.read(dimension,item['scope'])
            access = ticket[attribute]
            reasons[attribute] = '通用授权' if '*' in rule.allow else '精确授权'
            if not rule.accepts(access):
                raise ValueError(f'通告不再允许{attribute}')
        source[uid] = reasons
    return source
