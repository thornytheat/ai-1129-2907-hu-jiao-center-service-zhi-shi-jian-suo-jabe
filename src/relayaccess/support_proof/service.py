from dataclasses import asdict
from .record import select, retrieval_labels, handoff_label, next_step_list

def run(case, previous):
    active = previous['entitlement']['applicable']
    selections = previous['answer_selection']['selections']
    citations,hints = select(selections,active)
    seen = {bulletin['uid'] for bulletin in active}
    labels = [uid for uid in case['query'].get('expected',()) if uid in seen]
    scores = retrieval_labels(citations,labels)
    actions = next_step_list(hints)
    return {
        'summary':handoff_label(citations,hints),
        'metrics':{'口播证据':len(citations),'需追问':len(hints),'复核召回率':scores['state'] if scores['recall'] is None else round(scores['recall'],3)},
        'rows':[{'id':row.uid,'title':row.title,'detail':row.quote,'value':round(row.confidence,3)} for row in citations],
        'proof':[asdict(row) for row in citations],
        'follow_up':dict(hints),
        'handoff_actions':actions,
    }
