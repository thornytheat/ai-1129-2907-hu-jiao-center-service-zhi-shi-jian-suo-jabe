"""追问工作台对外服务：构建会话状态、给出首选追问、接收答复。"""
from .contracts import AnswerRecord, FollowUpState
from .probe import apply_transcript, initial_symptoms, probe
from .ranking import handoff, plan_questions


def build_state(case, transcript=()):
    """依据当前答复记录重算候选、追问与口播出口。

    每次调用都从原始来电时点重新取公告快照并重放管线，因此：
    - 来电之后发布的公告永远不进入回放（版本阶段半开区间拦截）；
    - 越权或未获准口播的公告不参与选题（权限阶段裁剪）；
    - 客户否定的症状会让依赖它的公告退出口播候选；
    - 上游公告更新后，重算结果自动采用新快照。
    """
    base_confirmed, base_denied = initial_symptoms(case)
    records = tuple(_coerce_turn(turn) for turn in transcript)
    confirmed, denied = apply_transcript(base_confirmed, base_denied, records)
    candidates, snapshot_at = probe(case, confirmed, denied)
    readable = tuple(item for item in candidates if item.readable)
    # 工作台只为证据还不够的来电选题；已有获准原话时停止追问。
    questions = () if readable else plan_questions(candidates, confirmed, denied)
    should_handoff, reason = handoff(candidates, questions)
    return FollowUpState(
        scenario=case['query']['id'],
        snapshot_at=snapshot_at,
        confirmed=tuple(sorted(confirmed)),
        denied=tuple(sorted(denied)),
        candidates=candidates,
        questions=questions,
        readable=readable,
        handoff=should_handoff,
        handoff_reason=reason,
        transcript=records,
    )


def propose(case, transcript=()):
    """返回首选追问；证据已足或无可问症状时返回 None。"""
    state = build_state(case, transcript)
    return state.questions[0] if state.questions else None


def accept_answer(case, symptom, confirmed, transcript=()):
    """登记客户答复并重算。症状必须来自当前可选追问，防止越权提问。"""
    state = build_state(case, transcript)
    askable = {plan.symptom for plan in state.questions}
    if symptom not in askable:
        raise ValueError('该症状不在当前追问范围内')
    if not isinstance(confirmed, bool):
        raise ValueError('答复结论须为布尔值')
    chosen = next(plan for plan in state.questions if plan.symptom == symptom)
    record = AnswerRecord(symptom=symptom, confirmed=confirmed, wording=chosen.wording)
    return build_state(case, (*state.transcript, record))


def _coerce_turn(turn):
    if isinstance(turn, AnswerRecord):
        return turn
    if not isinstance(turn, dict):
        raise ValueError('追问答复格式无效')
    return AnswerRecord(
        symptom=str(turn['symptom']),
        confirmed=bool(turn['confirmed']),
        wording=str(turn.get('wording', '')),
    )
