from relayaccess.bilingual_recall.language_lanes import shingles, recall
from relayaccess.bilingual_recall.contracts import Bag

D={'uid':'X','title':'LOS 红灯','examples':['optical signal down'],'concepts':['光信号'],'confirm_before_reading':['光信号','复位']}

def test_cosine_exact_reference(): assert Bag.from_tokens(['A']).similarity(Bag.from_tokens(['A']))==1

def test_empty_query_lane_safe(): assert not recall('📞',[],[D])

def test_single_english_alias(): assert 'latin:los' in set(shingles('ＬＯＳ'))

def test_bigram_han_recall(): assert 'han2:红灯' in set(shingles('ONU红灯'))

def test_sequence_batch_cannot_shift_target_scores():
    # TRAP-53
    extra=D|{'uid':'Y','title':'光猫入网'}
    one=recall('红灯',['光信号'],[D])[0]
    assert one in recall('红灯',['光信号'],[extra,D])

def test_missing_required_check_separate(): assert recall('LOS',['光信号'],[D])[0].extra_checks==('复位',)

def test_channel_evidence_counts_overlap_once():
    from relayaccess.bilingual_recall.contracts import RecalledScript
    from relayaccess.bilingual_recall.language_lanes import channel_breakdown

    recall_set = [RecalledScript('phrase',.5,0,(),()), RecalledScript('both',.95,.6,('红灯',),('编号',)),
                  RecalledScript('concept',0,.5,('欠费',),())]
    figures = channel_breakdown(recall_set)
    assert figures == {'两路同中':1,'只中词形':1,'只中症状':1,'需再确认':1}
    assert sum(value for name,value in figures.items() if name!='需再确认') == len(recall_set)
