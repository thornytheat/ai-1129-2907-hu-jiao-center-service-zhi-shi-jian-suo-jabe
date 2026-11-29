from relayaccess.answer_selection.calibration import choose, fit, locate

GOOD={'article':'OK','textual':1.,'symptom':1.,'covered':['光信号'],'extra_checks':[]}
TRAIN=[{'plan':'家宽','audit':str(i),'reviewed':'2026-10-01','accepted':True,'signal':.8} for i in range(8)]

def test_out_of_domain_high_lexical_refuses():
    # TRAP-44
    row=GOOD|{'symptom':0,'covered':[]}
    assert choose([row],[(.96,20)]*4)[0].state=='待澄清症状'

def test_reliable_signal_permits_script(): assert choose([GOOD],list(fit(TRAIN,'2026-11-29','家宽')))[0].state=='可以口播'

def test_small_sample_does_not_pass(): assert choose([GOOD],list(fit(TRAIN[:2],'2026-11-29','家宽')))[0].state=='历史核验不足'

def test_zero_labels_retains_prior(): assert list(fit([],'2026-11-29','家宽'))==[(.5,0)]*4

def test_time_split_never_counts_same_day():
    # TRAP-42
    assert list(fit(TRAIN,'2026-10-01','家宽'))==[(.5,0)]*4

def test_bucket_exact_boundary_is_right(): assert locate(.5)==2

def test_duplicate_conflicting_reviews_are_order_independent():
    first = TRAIN[0]
    revisions = TRAIN + [first | {'accepted':False}]
    forward = list(fit(revisions, '2026-11-29', '家宽'))
    backward = list(fit(reversed(revisions), '2026-11-29', '家宽'))
    assert forward == backward
    assert forward[-1] == (8/9, 7)


def test_estimated_reliability_matches_exact_beta_prior_reference():
    reviewed = [TRAIN[0], TRAIN[1] | {'accepted':False}, TRAIN[2],TRAIN[3]]
    calibrated = list(fit(reviewed, '2026-11-29', '家宽'))
    accepted_prior = 3 + 1
    total_prior = 4 + 2
    assert calibrated[-1] == (accepted_prior/total_prior,4)
    assert choose([GOOD],calibrated)[0].state == '可以口播'
