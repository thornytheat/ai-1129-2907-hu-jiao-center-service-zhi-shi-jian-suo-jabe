from dataclasses import asdict
from .language_lanes import recall, full_match_count, channel_breakdown

def run(case, previous):
    allowed = previous['entitlement']['applicable']
    records = {entry['uid']:entry for entry in allowed}
    raw = previous['service_intent']
    hits = recall(raw['ticket']['call'],raw['symptoms'],allowed)
    coverage = channel_breakdown(hits)
    cleared = full_match_count(hits)
    return {
        'summary':'口语字片与领域症状分别计分',
        'metrics':{'召回通告':len(hits),'症状完整':cleared,'两路同中':coverage['两路同中']},
        'rows':[{'id':hit.article,'title':records[hit.article]['title'],
                 'detail':('待追问 '+ '、'.join(hit.extra_checks)) if hit.extra_checks else '已确认 '+ ('、'.join(hit.covered) or '无'),
                 'value':round(hit.textual,4)} for hit in hits],
        'signals':[asdict(hit) for hit in hits],
        'recall_attribution':coverage,
    }
