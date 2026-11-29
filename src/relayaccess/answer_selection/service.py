from dataclasses import asdict
from .calibration import fit, choose, calibration_coverage

def run(case, previous):
    ticket = previous['service_intent']['ticket']
    recalled = previous['bilingual_recall']['signals']
    history = list(fit(case['reviews'],ticket['timestamp'],ticket['subscription']))
    selected = choose(recalled,history)
    articles = {doc['uid']:doc['title'] for doc in previous['entitlement']['applicable']}
    return {
        'summary':'可口播须有已确认症状及对应的历史质量抽查',
        'metrics':{'可口播':sum(item.state=='可以口播' for item in selected),'待核对':sum(item.state!='可以口播' for item in selected)},
        'rows':[{'id':row.result.article,'title':articles[row.result.article],
                 'detail':f'{row.state} · 同桶抽查 {row.calibration_size} 条', 'value':round(row.reliability,4)} for row in selected],
        'selections':[asdict(row) for row in selected],
        'review_coverage':calibration_coverage(history),
    }
