from relayaccess.entitlement.scope import eligibility, trim

D={'market':'宁波','subscription':'home','channel':'电话','audience':'客户'}
RULE={x:{'allow':['*']} for x in ('markets','plans','channels','audiences')}
NOTE={'key':'R','cohort':'M','seq':1,'scope':RULE,'ready_for_call':True,'script':'已批准的复核指引'}

def test_explicit_deny_wins_allow():
    x=NOTE|{'scope':RULE|{'markets':{'allow':['*'],'deny':['宁波']}}}
    assert eligibility(x,D)==('market',)

def test_partial_scope_is_not_universal(): assert eligibility(NOTE|{'scope':{}},D)==('bad_definition',)

def test_matching_uid_stable(): assert trim([NOTE],D,[])[0][0]['uid']=='R@M#1'

def test_unapproved_draft_not_readable(): assert trim([NOTE|{'ready_for_call':False}],D,[])[1]['unapproved_script']==1

def test_related_symptom_negation(): assert not trim([NOTE|{'negative_concepts':['LOSS']}],D,['LOSS'])[0]

def test_region_and_product_fail_independently():
    x=NOTE|{'scope':RULE|{'markets':{'allow':['慈溪']},'plans':{'allow':['hotel']}}}
    assert eligibility(x,D)==('market','subscription')

def test_combined_project_role_and_geography_evidence():
    from relayaccess.entitlement.scope import evidence_surface

    applicable = NOTE | {'uid':'N@M#1','scope':RULE | {'markets':{'allow':['宁波']},'plans':{'allow':['home']}}}
    evidence = evidence_surface([applicable], D)
    assert evidence['N@M#1'] == {
        'market':'精确授权', 'subscription':'精确授权',
        'channel':'通用授权', 'audience':'通用授权',
    }


def test_expired_authorization_fails_evidence_even_if_uid_matches():
    import pytest
    from relayaccess.entitlement.scope import evidence_surface

    applicable = NOTE | {'uid':'N@M#1','scope':RULE | {'markets':{'allow':['杭州']}}}
    with pytest.raises(ValueError, match='客户范围无法复核'):
        evidence_surface([applicable], D)
