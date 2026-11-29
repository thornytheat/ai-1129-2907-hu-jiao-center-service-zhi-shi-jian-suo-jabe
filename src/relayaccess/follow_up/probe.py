"""按来电时点与当前证据重放既有管线，产出追问候选。

越权公告在服务权限阶段被裁剪，公告版本阶段已保证来电之后发布的公告
不进入快照；客户答复只改变症状集合，随后整条管线重新计算，因此上游
公告更新后追问与口播依据都会随之刷新。
"""
from ..answer_selection.calibration import fit, choose
from ..bilingual_recall.language_lanes import recall
from ..bulletin_versions.timeslice import shelf
from ..entitlement.scope import trim
from ..service_intent.contracts import Ticket
from ..service_intent.speech import scan, signal
from .contracts import AnswerRecord, CandidateView


def _ticket(case):
    raw = case['query']
    return Ticket.read(raw)


def initial_symptoms(case):
    """从原始来电摘记提取已确认与已否定症状。"""
    ticket = _ticket(case)
    hits = scan(ticket.call, case['phrasebook'])
    confirmed_map, negated = signal(hits)
    return tuple(sorted(confirmed_map)), tuple(negated)


def apply_transcript(base_confirmed, base_denied, transcript):
    """把客户追问答复叠加到原始症状上；后答覆盖前答。"""
    confirmed, denied = set(base_confirmed), set(base_denied)
    for answer in transcript:
        if not isinstance(answer, AnswerRecord):
            raise ValueError('追问答复格式无效')
        confirmed.discard(answer.symptom)
        denied.discard(answer.symptom)
        if answer.confirmed:
            confirmed.add(answer.symptom)
        else:
            denied.add(answer.symptom)
    return confirmed, denied


def probe(case, confirmed, denied):
    """重放版本、权限、召回与校准，返回带状态的候选视图。

    越权与未获准口播的公告在 :func:`trim` 内被排除，因此不会参与选题，
    也不会出现在任何追问的影响范围里。
    """
    ticket = _ticket(case)
    snapshot, _ = shelf(case['bulletins'], ticket.timestamp)
    applicable, _ = trim(snapshot, ticket.__dict__, sorted(denied))
    by_uid = {entry['uid']: entry for entry in applicable}
    signals = recall(ticket.call, sorted(confirmed), applicable)
    history = list(fit(case['reviews'], ticket.timestamp, ticket.subscription))

    views = []
    for decision in choose([asdict_signal(hit) for hit in signals], history):
        entry = by_uid[decision.result.article]
        views.append(CandidateView(
            uid=entry['uid'],
            title=entry['title'],
            concepts=tuple(sorted(entry['concepts'])),
            required=tuple(sorted(entry.get('confirm_before_reading', []))),
            script=entry['script'],
            effective=entry['effective'],
            seq=entry['seq'],
            score=round(decision.reliability, 4),
            state=decision.state,
        ))
    return tuple(views), ticket.timestamp


def asdict_signal(hit):
    return {'article': hit.article, 'textual': hit.textual, 'symptom': hit.symptom,
            'covered': list(hit.covered), 'extra_checks': list(hit.extra_checks)}
