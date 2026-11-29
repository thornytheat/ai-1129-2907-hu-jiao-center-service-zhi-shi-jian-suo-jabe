"""把追问会话状态翻译成工作台与接口需要的公开结果。"""
from hashlib import sha256

from ..support_proof.contracts import CallCitation
from .contracts import FollowUpState


def approved_quotes(state: FollowUpState):
    """答复后可口播时，输出获准原话并附公告指纹，绝不重写话术。"""
    quotes = []
    for item in state.readable:
        citation = CallCitation(
            uid=item.uid,
            title=item.title,
            quote=item.script,
            effective=item.effective,
            seq=item.seq,
            fingerprint=sha256(item.script.encode('utf-8')).hexdigest(),
            confidence=item.score,
        )
        quotes.append({
            'uid': citation.uid,
            'title': citation.title,
            'quote': citation.quote,
            'effective': citation.effective,
            'seq': citation.seq,
            'fingerprint': citation.fingerprint,
            'confidence': citation.confidence,
        })
    return quotes


def question_payload(plan):
    return {
        'symptom': plan.symptom,
        'wording': plan.wording,
        'rationale': plan.rationale,
        'preference': plan.preference,
        'branch_coverage': plan.branch_coverage,
        'discriminates': plan.discriminates,
        'targets_top': plan.targets_top,
        'affected_articles': list(plan.affected),
        'branches': {'答有可指引': plan.yes_still_guided,
                     '答无可指引': plan.no_still_guided},
    }


def candidate_payload(item):
    return {
        'uid': item.uid,
        'title': item.title,
        'state': item.state,
        'required': list(item.required),
        'concepts': list(item.concepts),
        'score': item.score,
    }


def render(state: FollowUpState):
    """完整公开视图：证据、追问、获准原话或转人工。"""
    quotes = approved_quotes(state)
    return {
        'summary': _summary(state, quotes),
        'metrics': {
            '授权候选': len(state.candidates),
            '可追问症状': len(state.questions),
            '获准口播': len(quotes),
            '转人工': int(state.handoff),
        },
        'rows': [_row_for_plan(plan) for plan in state.questions],
        'snapshot_at': state.snapshot_at,
        'confirmed': list(state.confirmed),
        'denied': list(state.denied),
        'questions': [question_payload(plan) for plan in state.questions],
        'candidates': [candidate_payload(item) for item in state.candidates],
        'approved_quotes': quotes,
        'handoff': state.handoff,
        'handoff_reason': state.handoff_reason,
        'transcript': [{'symptom': turn.symptom, 'confirmed': turn.confirmed,
                        'wording': turn.wording} for turn in state.transcript],
    }


def _summary(state, quotes):
    if quotes:
        return '答复后取得获准原话，可向客户口播'
    if state.handoff:
        return state.handoff_reason
    if state.questions:
        return '证据不足，按选题依据向来电人补问'
    return '当前证据下没有可执行动作，转人工复核'


def _row_for_plan(plan):
    return {
        'id': plan.symptom,
        'title': plan.preference,
        'detail': plan.rationale,
        'value': plan.branch_coverage,
    }
