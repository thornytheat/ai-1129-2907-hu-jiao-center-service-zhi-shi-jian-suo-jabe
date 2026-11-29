import pytest
from relayaccess.service_intent.speech import scan, signal
from relayaccess.service_intent.contracts import Ticket

BOOK=[{'concept':'LOS','phrases':['LOS','红灯','闪红灯']},{'concept':'BANK','phrases':['扣款','auto debit']}]

def test_bilingual_synonyms_merge():
    # TRAP-22
    assert signal(scan('ＬＯＳ 红灯',BOOK))[0]=={'LOS':['los','红灯']}

def test_negated_phrase_vetoes(): assert signal(scan('红灯，没有LOS',BOOK))==( {},['LOS'])

def test_alias_does_not_match_subword(): assert scan('lost access',BOOK)==[]

def test_punctuation_breaks_negation_scope(): assert signal(scan('没有扣款，红灯',BOOK))[0]=={'LOS':['红灯']}

def test_reversed_dictionary_stable(): assert scan('扣款 红灯',BOOK)==scan('扣款 红灯',list(reversed(BOOK)))

def test_timezone_required():
    with pytest.raises(ValueError): Ticket.read({'at':'2026-11-29T13:00:00'})
