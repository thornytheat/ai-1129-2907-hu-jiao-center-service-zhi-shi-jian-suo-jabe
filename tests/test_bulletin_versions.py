from relayaccess.bulletin_versions.timeslice import shelf

STAMP='2026-11-29T09:00:00Z'
ROW={'key':'U','cohort':'M','seq':1,'effective':'2026-10-01T00:00:00Z','announce':'2026-09-30T00:00:00Z'}

def test_future_announcement_visible_never_in_history():
    # TRAP-42
    late=ROW|{'seq':2,'announce':'2026-11-30T00:00:00Z'}
    assert shelf([ROW,late],STAMP)[0]==[ROW]

def test_draft_is_ignored(): assert shelf([ROW,ROW|{'seq':2,'action':'prepare'}],STAMP)[0]==[ROW]

def test_withdrawal_overrides(): assert not shelf([ROW,ROW|{'seq':2,'action':'withdraw'}],STAMP)[0]

def test_expires_as_half_open(): assert not shelf([ROW|{'expires':STAMP}],STAMP)[0]

def test_scope_versions_independent(): assert len(shelf([ROW,ROW|{'cohort':'R'}],STAMP)[0])==2

def test_same_version_conflict_rejects_both(): assert shelf([ROW,ROW|{'text':'矛盾'}],STAMP)[1]['版本冲突']==1
