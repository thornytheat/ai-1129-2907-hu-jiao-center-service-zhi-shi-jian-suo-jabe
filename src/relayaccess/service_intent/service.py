from dataclasses import asdict
from .contracts import Ticket
from .speech import scan, signal, audit_matches

def run(case, previous):
    ticket = Ticket.read(case['query'])
    hits = scan(ticket.call,case['phrasebook'])
    indications, negated = signal(hits)
    rows = [{'id':f'{hit.intent}:{hit.phrase}:{int(hit.negated)}','title':hit.phrase,
              'detail':hit.intent,'value':'排除' if hit.negated else '识别'} for hit in hits]
    return {
        'summary':f'{ticket.market} · {ticket.subscription} · {ticket.locale}',
        'metrics':{'确认症状':len(indications),'被否定症状':len(negated)},
        'rows':rows,
        'ticket':asdict(ticket),
        'symptoms':indications,
        'exclusions':negated,
        'audit':audit_matches(indications, negated),
    }
