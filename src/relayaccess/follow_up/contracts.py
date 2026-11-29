"""追问工作台的只读数据结构。"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class CandidateView:
    """参与追问选题的公告候选，只来自来电时点快照内的授权公告。"""

    uid: str
    title: str
    concepts: tuple[str, ...]
    required: tuple[str, ...]
    script: str
    effective: str
    seq: int
    score: float
    state: str

    @property
    def blocked_symptoms(self):
        """仍需客户确认才能口播的症状；非症状阻断时为空。"""
        if self.state != '待澄清症状':
            return ()
        return self.required

    @property
    def readable(self):
        return self.state == '可以口播'


@dataclass(frozen=True)
class QuestionPlan:
    """一条可向客户提出的追问及其选题依据。"""

    symptom: str
    wording: str
    rationale: str
    preference: str
    branch_coverage: int
    discriminates: int
    targets_top: bool
    affected: tuple[str, ...]
    yes_still_guided: int
    no_still_guided: int


@dataclass(frozen=True)
class AnswerRecord:
    """客户对某条追问的答复，存在与否定两个方向。"""

    symptom: str
    confirmed: bool
    wording: str


@dataclass(frozen=True)
class FollowUpState:
    """一次追问会话在当前证据下的完整状态。"""

    scenario: str
    snapshot_at: str
    confirmed: tuple[str, ...]
    denied: tuple[str, ...]
    candidates: tuple[CandidateView, ...]
    questions: tuple[QuestionPlan, ...]
    readable: tuple[CandidateView, ...]
    handoff: bool
    handoff_reason: str
    transcript: tuple[AnswerRecord, ...] = field(default_factory=tuple)
