import pytest

from relayaccess.follow_up.ranking import handoff, plan_questions
from relayaccess.follow_up.service import accept_answer, build_state, propose
from relayaccess.follow_up.outcomes import approved_quotes, render
from relayaccess.scenarios import select


def view(scenario, transcript=()):
    return render(build_state(select(scenario), transcript))


def test_targeted_question_targets_top_candidate_missing_symptom():
    # 只够问一次时，补问首选公告缺的症状
    data = view('followup')
    first = data['questions'][0]
    assert first['symptom'] == '室内布线'
    assert first['preference'] == '首选补问'
    assert first['targets_top'] is True
    assert 'BND-518@华东服务#1' in first['affected_articles']


def test_discriminating_question_reports_both_answer_branches():
    # 能区分多条公告的症状，答有或没有都可能拿到指引
    data = view('followup')
    split = next(item for item in data['questions'] if item['symptom'] == '楼宇总闸')
    assert split['preference'] == '区分补问'
    assert split['branches'] == {'答有可指引': 1, '答无可指引': 1}
    assert split['discriminates'] == 1


def test_question_ranking_combines_guidance_on_both_branches():
    # 选题结合两种答复能拿到的指引：两侧覆盖高者排前
    data = view('followup')
    coverage = [item['branch_coverage'] for item in data['questions']]
    assert coverage == sorted(coverage, reverse=True)
    assert data['questions'][0]['branch_coverage'] >= data['questions'][1]['branch_coverage']


def test_out_of_scope_bulletin_never_enters_question_pool():
    # 越权公告不能参与选题或出现在追问里
    data = view('followup')
    joined = str(data['questions']) + str(data['candidates'])
    assert 'BND-612' not in joined


def test_announcement_after_call_never_enters_point_in_time_replay():
    # TRAP-42 在追问工作台同样生效：来电之后发布的公告不进入原时点回放
    data = view('followup')
    assert all('BND-900' not in item['uid'] for item in data['candidates'])
    assert data['snapshot_at'] < '2026-11-30'


def test_yes_answer_unlocks_approved_verbatim_script():
    # 答有就可能拿到最贴切的指引，且输出获准原话不重写
    state = accept_answer(select('followup'), '室内布线', True)
    payload = render(state)
    assert payload['questions'] == []
    quotes = payload['approved_quotes']
    assert [item['uid'] for item in quotes] == ['BND-518@华东服务#1']
    bulletin = next(row for row in select('followup')['bulletins']
                    if row['key'] == 'BND-518')
    assert quotes[0]['quote'] == bulletin['script']
    assert quotes[0]['fingerprint']
    assert payload['handoff'] is False


def test_denied_symptom_removes_dependent_bulletins_from_reading_pool():
    # 客户否认症状后，依赖该症状的公告退出口播候选且不再被追问
    state = accept_answer(select('followup'), '室内布线', False)
    payload = render(state)
    asked = {item['symptom'] for item in payload['questions']}
    assert '室内布线' not in asked
    assert '室内布线' in payload['denied']
    for candidate in payload['candidates']:
        if candidate['uid'].startswith(('BND-518', 'BND-520')):
            assert candidate['state'] == '待澄清症状'


def test_all_denials_end_in_human_handoff_with_insufficient_evidence():
    first = accept_answer(select('followup'), '室内布线', False)
    second = accept_answer(select('followup'), '楼宇总闸', False,
                           transcript=first.transcript)
    payload = render(second)
    assert payload['handoff'] is True
    assert '转人工' in payload['handoff_reason']
    assert payload['approved_quotes'] == []


def test_no_authorized_bulletin_hands_off_directly():
    payload = view('exception')
    assert payload['handoff'] is True
    assert payload['questions'] == []
    assert '无授权公告' in payload['handoff_reason']


def test_existing_evidence_skips_follow_up_and_quotes_approved_script():
    payload = view('baseline')
    assert payload['questions'] == []
    assert payload['handoff'] is False
    assert {item['uid'] for item in payload['approved_quotes']} == {
        'BND-121@华东服务#1', 'BND-233@华东服务#1', 'BND-328@华东服务#1'}


def test_answer_must_reference_a_current_question():
    with pytest.raises(ValueError):
        accept_answer(select('followup'), '室内布线', True,
                      transcript=[{'symptom': '室内布线', 'confirmed': True}])
    with pytest.raises(ValueError):
        accept_answer(select('followup'), '越权症状', True)


def test_transcript_answers_are_recomputed_from_fresh_snapshot():
    # 上游公告更新后重算当前追问及口播依据：同一 transcript 结果稳定可复算
    transcript = [{'symptom': '室内布线', 'confirmed': True}]
    first = render(build_state(select('followup'), transcript))
    second = render(build_state(select('followup'), transcript))
    assert first == second


def test_propose_returns_nothing_when_evidence_is_complete():
    assert propose(select('baseline')) is None
    plan = propose(select('followup'))
    assert plan is not None and plan.symptom == '室内布线'


def _candidate(uid, required=(), state='待澄清症状', concepts=('楼内检修',)):
    from relayaccess.follow_up.contracts import CandidateView
    return CandidateView(uid=uid, title=uid, concepts=tuple(concepts),
                         required=tuple(required), script='原话', effective='2026-09-03',
                         seq=1, score=0.5, state=state)


def test_ranking_prefers_question_keeping_guidance_on_either_answer():
    # 共用症状同时卡住两条公告，两侧覆盖高于只卡单条的专属症状
    base = ('楼内检修',)
    candidates = (
        _candidate('A', required=('共用',), concepts=base + ('共用',)),
        _candidate('B', required=('共用', '专属'), concepts=base + ('共用', '专属')),
        _candidate('C', required=('专属',), concepts=base + ('专属',)),
    )
    plans = plan_questions(candidates, confirmed={'楼内检修'}, denied=set())
    shared = next(plan for plan in plans if plan.symptom == '共用')
    split = next(plan for plan in plans if plan.symptom == '专属')
    assert plans[0].symptom == '共用'
    assert shared.discriminates == 2 and shared.affected == ('A', 'B')
    assert shared.branch_coverage >= split.branch_coverage


def test_two_sided_question_keeps_guidance_when_answer_is_no():
    # 区分补问：答没有时，不依赖该症状的公告仍可指引
    base = ('楼内检修',)
    candidates = (
        _candidate('A', required=('可选',), concepts=base + ('可选',)),
        _candidate('B', required=(), concepts=base, state='可以口播'),
    )
    plans = plan_questions(candidates, confirmed={'楼内检修'}, denied=set())
    only = plans[0]
    assert only.symptom == '可选'
    assert only.yes_still_guided == 2 and only.no_still_guided == 1


def test_handoff_when_only_calibration_blocks_remain():
    candidates = (_candidate('A', state='历史核验不足', required=()),)
    should_handoff, reason = handoff(candidates, ())
    assert should_handoff and '质量门槛' in reason


def test_tie_breaking_is_deterministic_by_symptom_name():
    top = _candidate('TOP', required=('顶症状',), concepts=('楼内检修', '顶症状'))
    left = _candidate('A', required=('甲症状',), concepts=('楼内检修', '甲症状'))
    right = _candidate('B', required=('乙症状',), concepts=('楼内检修', '乙症状'))
    order_a = [plan.symptom for plan in plan_questions(
        (top, left, right), {'楼内检修'}, set())]
    order_b = [plan.symptom for plan in plan_questions(
        (top, right, left), {'楼内检修'}, set())]
    assert order_a == order_b == ['顶症状', '乙症状', '甲症状']


def test_approved_quotes_carry_sha256_fingerprint():
    state = build_state(select('baseline'))
    quotes = approved_quotes(state)
    assert all(len(item['fingerprint']) == 64 for item in quotes)


@pytest.fixture
def client():
    from fastapi.testclient import TestClient
    from relayaccess.api import app
    return TestClient(app)


def test_follow_up_endpoint_lists_questions_and_excludes_overreach(client):
    reply = client.get('/api/follow-up/followup')
    assert reply.status_code == 200
    data = reply.json()
    assert data['metrics']['获准口播'] == 0
    assert data['questions'][0]['symptom'] == '室内布线'
    assert 'BND-612' not in str(data)
    assert 'BND-900' not in str(data)


def test_answer_endpoint_returns_approved_quote(client):
    reply = client.post('/api/follow-up/followup/answer',
                        json={'symptom': '室内布线', 'confirmed': True, 'transcript': []})
    assert reply.status_code == 200
    data = reply.json()
    assert data['approved_quotes'][0]['uid'] == 'BND-518@华东服务#1'
    assert data['handoff'] is False


def test_denial_then_handoff_over_http(client):
    first = client.post('/api/follow-up/followup/answer',
                        json={'symptom': '室内布线', 'confirmed': False, 'transcript': []}).json()
    second = client.post('/api/follow-up/followup/answer',
                         json={'symptom': '楼宇总闸', 'confirmed': False,
                               'transcript': first['transcript']})
    data = second.json()
    assert data['handoff'] is True
    assert data['approved_quotes'] == []


def test_unknown_question_is_rejected(client):
    reply = client.post('/api/follow-up/followup/answer',
                        json={'symptom': '越权症状', 'confirmed': True, 'transcript': []})
    assert reply.status_code == 422


def test_unknown_scenario_returns_404(client):
    assert client.get('/api/follow-up/missing').status_code == 404


def test_follow_up_page_is_served(client):
    reply = client.get('/follow-up')
    assert reply.status_code == 200
    assert '来电追问工作台' in reply.text
