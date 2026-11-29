"""按业务依赖顺序执行本工程各子包。"""
from .presentation import display_stage, seal
from .scenarios import select
from .service_intent.service import run as service_intent
from .bulletin_versions.service import run as bulletin_versions
from .entitlement.service import run as entitlement
from .bilingual_recall.service import run as bilingual_recall
from .answer_selection.service import run as answer_selection
from .support_proof.service import run as support_proof

NAME = '呼叫中心服务知识检索'
STAGES = (
    ('service_intent', '来电意图', service_intent),
    ('bulletin_versions', '公告版本', bulletin_versions),
    ('entitlement', '服务权限', entitlement),
    ('bilingual_recall', '双语检索', bilingual_recall),
    ('answer_selection', '话术选择', answer_selection),
    ('support_proof', '依据核对', support_proof),
)


def replay(identifier: str) -> dict:
    case = select(identifier)
    outputs = {}
    public = []
    for key, label, operate in STAGES:
        calculated = operate(case, outputs)
        public.append(display_stage(key, label, calculated))
        outputs[key] = calculated
    query = case['query']
    result = {'project': NAME, 'scenario': {'id': identifier, 'label': query['label']},
              'stages': public}
    result['digest'] = seal(result)
    return result
