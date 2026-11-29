"""来电追问工作台的 HTTP 接口。"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..follow_up.outcomes import render
from ..follow_up.service import accept_answer, build_state
from ..scenarios import UnknownScenario, select

router = APIRouter(prefix='/api/follow-up', tags=['follow-up'])


class AnswerIn(BaseModel):
    symptom: str = Field(min_length=1, max_length=40)
    confirmed: bool
    transcript: list[dict] = Field(default_factory=list)


def _load(scenario: str):
    try:
        return select(scenario)
    except UnknownScenario as error:
        raise HTTPException(404, '该业务场景不存在') from error


@router.get('/{scenario}')
def current_state(scenario: str):
    """返回来电时点快照下的候选、首选追问与口播出口。"""
    return render(build_state(_load(scenario)))


@router.post('/{scenario}/answer')
def answer(scenario: str, payload: AnswerIn):
    """登记客户答复，重算追问与获准原话；证据不足时给出转人工原因。"""
    case = _load(scenario)
    try:
        state = accept_answer(
            case, payload.symptom, payload.confirmed, payload.transcript)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return render(state)
