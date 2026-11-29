from relayaccess.support_proof.record import select, retrieval_labels, handoff_label

D={'uid':'U','title':'光信号','seq':4,'script':'确认网关灯状态。','effective':'2026-01-01','ready_for_call':True}
YES={'result':{'article':'U','missing':[]},'state':'可以口播','reliability':.85}

def test_empty_expectation_is_undefined():
    # TRAP-43
    assert retrieval_labels([],[])=={'recall':None,'missing':None,'state':'无已验正例'}

def test_cannot_quote_hidden_id(): assert not select([YES],[])[0]

def test_duplicates_eliminated_by_uid(): assert len(select([YES,YES],[D])[0])==1

def test_quote_preserves_raw_text(): assert select([YES],[D])[0][0].quote==D['script']

def test_changed_source_refuses_verification(): assert not select([YES],[D])[0][0].matches(D|{'script':'即刻复位'})

def test_follow_up_reason_used_when_no_evidence():
    got,hints=select([YES|{'state':'待澄清症状','result':{'article':'U','missing':['红灯']}}],[D])
    assert handoff_label(got,hints)=='证据不足，先向来电人补充确认'

def test_handoff_prioritizes_prevalent_confirmations():
    from relayaccess.support_proof.record import next_step_list

    steps = next_step_list({'复位完成':2,'历史核验不足':3,'网关红灯':1},limit=2)
    assert [item['key'] for item in steps] == ['历史核验不足','复位完成']
    assert steps[0]['affected_articles'] == 3
    assert steps[1]['reason'] == '请确认客户侧是否出现复位完成'


def test_proof_attests_publication_date_and_schema_version():
    quote = select([YES],[D])[0][0]
    assert quote.matches(D)
    assert not quote.matches(D | {'effective':'2026-12-01'})
    assert not quote.matches(D | {'seq':5})
    assert quote.confidence == YES['reliability']
