"""追问选题：在首选公告的针对性与答复两侧的指引覆盖之间排序。"""
from .contracts import QuestionPlan

TARGET_WORD = '请确认客户侧是否出现{symptom}'
TARGET_RATIONALE = '首选公告{uid}仍缺该症状，答有即可取得最贴切指引'
SPLIT_RATIONALE = '该症状可区分 {n} 条公告，答有或没有都可能保留指引'
PREFERENCE_TARGET = '首选补问'
PREFERENCE_SPLIT = '区分补问'


def _blocked(candidates):
    return [item for item in candidates if item.state == '待澄清症状']


def _readable_after(candidates, confirmed, denied):
    """假设某条答复落地后，仍可口播或可经非症状门槛放行的候选。

    症状门槛按 required ⊆ confirmed 且不与 denied 相交判定；历史核验
    等其他阻断不在追问可解决的范围内，不计入「能拿到指引」。
    """
    guided = []
    for item in candidates:
        required = set(item.required)
        if required & denied:
            continue
        if not required <= confirmed:
            continue
        if not set(item.concepts) & confirmed:
            continue
        guided.append(item)
    return guided


def plan_questions(candidates, confirmed, denied):
    """为每个可追问症状生成一条选题计划，并按业务规则排序。"""
    blocked = _blocked(candidates)
    top = blocked[0] if blocked else None
    symptom_map = {}
    for item in blocked:
        # 客户已否定的症状会让依赖它的公告退出口播，不能再就同一症状追问。
        actionable = set(item.blocked_symptoms) - set(denied)
        for symptom in actionable:
            symptom_map.setdefault(symptom, set()).add(item.uid)

    plans = []
    for symptom in sorted(symptom_map):
        affected = tuple(sorted(symptom_map[symptom]))
        yes_confirmed, yes_denied = set(confirmed), set(denied)
        yes_confirmed.add(symptom)
        no_confirmed, no_denied = set(confirmed), set(denied)
        no_denied.add(symptom)
        yes_guided = _readable_after(candidates, yes_confirmed, yes_denied)
        no_guided = _readable_after(candidates, no_confirmed, no_denied)
        branch_coverage = len(yes_guided) + len(no_guided)
        targets_top = top is not None and symptom in top.blocked_symptoms
        discriminates = len(affected)
        if targets_top:
            preference = PREFERENCE_TARGET
            rationale = TARGET_RATIONALE.format(uid=top.uid)
        else:
            preference = PREFERENCE_SPLIT
            rationale = SPLIT_RATIONALE.format(n=discriminates)
        plans.append(QuestionPlan(
            symptom=symptom,
            wording=TARGET_WORD.format(symptom=symptom),
            rationale=rationale,
            preference=preference,
            branch_coverage=branch_coverage,
            discriminates=discriminates,
            targets_top=targets_top,
            affected=affected,
            yes_still_guided=len(yes_guided),
            no_still_guided=len(no_guided),
        ))

    # 先看答复两侧合计能保住多少指引（区分补问的优势），再让首选公告的
    # 针对性补问在平分时优先，随后看可区分公告数，最后按症状名稳定排序。
    return tuple(sorted(
        plans,
        key=lambda plan: (
            -plan.branch_coverage,
            not plan.targets_top,
            -plan.discriminates,
            plan.symptom,
        ),
    ))


def handoff(candidates, questions):
    """决定追问会话的出口。"""
    readable = [item for item in candidates if item.readable]
    if readable:
        return False, ''
    if questions:
        return False, ''
    if not candidates:
        return True, '适用范围内无授权公告，转人工核对'
    blocked = [item for item in candidates if item.state == '待澄清症状']
    if not blocked:
        states = sorted({item.state for item in candidates})
        return True, '候选公告均未过质量门槛（{states}），转人工复核'.format(
            states='、'.join(states))
    # 剩下的症状阻断全部来自客户已否定的症状，追问已无法解除。
    return True, '依赖症状均被客户否定，证据不足，转人工核对'
