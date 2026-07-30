import re
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Literal, cast

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from src.core.logger import get_logger
from src.core.memory import Memory
from src.modules.legal_notice.features.analyze.agents import (
    classify_intent,
    critique_draft,
    draft_legal_answer,
    extract_case_facts,
    judge_draft,
)
from src.modules.legal_notice.features.analyze.state import (
    AgentState,
    CaseFacts,
    CritiqueDecision,
    IntentDecision,
    JudgeDecision,
)
from src.modules.legal_notice.implementations.retrieval_adapter import RetrievalAdapter

logger = get_logger(__name__)

MAX_AGENT_STEPS: int = 8
MAX_DRAFTS: int = 2
MAX_CRITIC_REVISIONS: int = 1
MAX_JUDGE_REVISIONS: int = 1
INITIAL_RETRIEVAL_TOP_K: int = 5
EXPANDED_RETRIEVAL_TOP_K: int = 10
AgentNodeId = Literal[
    "intent",
    "direct",
    "facts",
    "retrieval",
    "advocate",
    "critic",
    "critic_revision",
    "judge",
    "judge_revision",
    "safe",
]
AGENT_NODE_IDS: frozenset[str] = frozenset(
    {
        "intent",
        "direct",
        "facts",
        "retrieval",
        "advocate",
        "critic",
        "critic_revision",
        "judge",
        "judge_revision",
        "safe",
    }
)
RETRIEVAL_NUMBER_PATTERN: re.Pattern[str] = re.compile(
    r"\b(?:rs\.?|inr)?\s*\d[\d,]*(?:\.\d+)?\s*(?:rupees?|%|percent|per cent)?\b",
    re.IGNORECASE,
)
LOAN_RECOVERY_TERMS: str = (
    "borrower loan recovery agent RBI fair conduct discharge duties responsibly "
    "communicate authorised recovery agent particulars email SMS before contact "
    "annual percentage rate APR Key Fact Statement KFS penal charges lending terms"
)
THREAT_RETRIEVAL_TERMS: str = (
    "BNS extortion fear injury death grievous hurt threat demand money deliver "
    "property criminal intimidation"
)


@dataclass(frozen=True)
class AgentGraphOutcome:
    answer: str
    citations: list[dict[str, object]]
    terminal_reason: str


@dataclass(frozen=True)
class AgentNodeEvent:
    event: Literal["agent_start", "agent_done"]
    node: AgentNodeId
    detail: str | None = None


AgentGraphStreamItem = AgentNodeEvent | AgentGraphOutcome


def _history(memory: Memory, session_id: str) -> str:
    turns = memory.recent_turns(session_id, limit=6)
    return "\n".join(f"{turn['role']}: {turn['content']}" for turn in turns)


def _direct_response(intent: str) -> str:
    responses: dict[str, str] = {
        "greeting": "Hello. I can help with loan notices, lender threats, next steps, and the legal excerpts behind an answer. What would you like to understand?",
        "capability": "I can explain loan notices and lender threats, identify next steps, and show relevant legal excerpts. I provide legal information, not a replacement for a lawyer or emergency services.",
        "urgent_safety": "If you are in immediate danger, move to a safe place and contact local emergency services or a trusted person now. I can help you document the legal issue after you are safe.",
        "clarification": "Please share the lender's threat, the amount claimed, and whether you received a written notice so I can assess the issue safely.",
        "unsupported": "I can help with Indian loan-notice and lender-threat questions. Please ask about the notice or threat you received.",
    }
    return responses[intent]


def _safe_abstention(reason: str) -> str:
    return (
        "I do not have enough supported legal evidence to answer that reliably. "
        "Please share the written notice, the lender's exact threat, and any relevant payment or cheque details."
    )


def _retrieval_query(english_query: str) -> str:
    normalized_query: str = " ".join(
        RETRIEVAL_NUMBER_PATTERN.sub(" ", english_query).split()
    )
    lowered_query: str = normalized_query.lower()
    if any(
        term in lowered_query
        for term in ("loan", "lender", "borrower", "recovery", "interest")
    ):
        normalized_query = f"{normalized_query} {LOAN_RECOVERY_TERMS}"
    if any(
        term in lowered_query
        for term in ("kill", "death", "hurt", "violence", "threat")
    ):
        normalized_query = f"{normalized_query} {THREAT_RETRIEVAL_TERMS}"
    return normalized_query


def _retrieve_citations(
    retrieval: RetrievalAdapter,
    english_query: str,
    top_k: int,
    phase: str,
) -> list[dict[str, object]]:
    retrieval_query: str = _retrieval_query(english_query)
    logger.info(
        "retrieval_query",
        phase=phase,
        english_query=english_query,
        retrieval_query=retrieval_query,
        top_k=top_k,
    )
    citations: list[dict[str, object]] = retrieval.retrieve(
        retrieval_query,
        top_k=top_k,
    )
    for rank, citation in enumerate(citations, start=1):
        score_value: object = citation.get("score")
        score: float | None = (
            float(score_value) if isinstance(score_value, int | float) else None
        )
        logger.info(
            "retrieved_chunk",
            phase=phase,
            rank=rank,
            score=score,
            chunk_id=str(citation.get("chunk_id", "")),
            citation_string=str(citation.get("citation_string", "")),
            act=str(citation.get("act", "")),
            content=str(citation.get("content", "")),
        )
    return citations


def _has_grounded_claim(state: AgentState) -> bool:
    draft = state.get("draft")
    if draft is None:
        return False
    available_ids: set[str] = {
        str(identifier)
        for citation in state.get("citations", [])
        for identifier in (
            citation.get("citation_string"),
            citation.get("chunk_id"),
        )
        if identifier
    }
    return any(
        claim.evidence_strength != "insufficient"
        and bool(set(claim.citation_ids) & available_ids)
        for claim in draft.claims
    )


def _citation_id_mapping(state: AgentState) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for citation in state.get("citations", []):
        citation_string: str = str(citation.get("citation_string", "")).strip()
        if not citation_string:
            continue
        mapping[citation_string] = citation_string
        chunk_id: str = str(citation.get("chunk_id", "")).strip()
        if chunk_id:
            mapping[chunk_id] = citation_string
    return mapping


def _resolved_judge_citation_ids(state: AgentState) -> set[str]:
    judge = state.get("judge")
    if judge is None:
        return set()
    mapping: dict[str, str] = _citation_id_mapping(state)
    return {
        mapping[citation_id]
        for citation_id in judge.citation_ids
        if citation_id in mapping
    }


def _citation_ids_exist(state: AgentState) -> bool:
    judge = state.get("judge")
    if judge is None or not judge.citation_ids:
        return False
    mapping: dict[str, str] = _citation_id_mapping(state)
    return all(citation_id in mapping for citation_id in judge.citation_ids)


def build_agent_graph(memory: Memory, retrieval: RetrievalAdapter):
    def intent_node(state: AgentState) -> dict[str, object]:
        next_steps: int = state["agent_steps"] + 1
        decision = classify_intent(
            state["english_query"],
            _history(memory, state["session_id"]),
        )
        logger.info(
            "agent_node",
            node="intent",
            intent=decision.intent,
            agent_steps=next_steps,
        )
        return {"agent_steps": next_steps, "intent": decision}

    def direct_response_node(state: AgentState) -> dict[str, object]:
        intent = state["intent"]
        return {
            "final_answer": _direct_response(intent.intent),
            "final_citation_ids": [],
            "terminal_reason": intent.intent,
        }

    def fact_node(state: AgentState) -> dict[str, object]:
        next_steps: int = state["agent_steps"] + 1
        facts = extract_case_facts(state["english_query"])
        for key, value in facts.model_dump().items():
            if isinstance(value, str) and value:
                memory.set_fact(state["session_id"], key, value)
        logger.info("agent_node", node="facts", agent_steps=next_steps)
        return {"agent_steps": next_steps, "facts": facts}

    def retrieval_node(state: AgentState) -> dict[str, object]:
        citations: list[dict[str, object]] = _retrieve_citations(
            retrieval,
            state["english_query"],
            INITIAL_RETRIEVAL_TOP_K,
            "initial",
        )
        logger.info("agent_node", node="retrieval", citation_count=len(citations))
        return {"citations": citations}

    def advocate_node(state: AgentState) -> dict[str, object]:
        next_steps: int = state["agent_steps"] + 1
        facts: CaseFacts = state["facts"]
        repair_instructions: list[str] = state.get("repair_instructions", [])
        draft = draft_legal_answer(
            state["english_query"],
            facts,
            _history(memory, state["session_id"]),
            state["citations"],
            repair_instructions,
        )
        draft_count: int = state["draft_count"] + 1
        logger.info(
            "agent_node",
            node="advocate",
            agent_steps=next_steps,
            draft_count=draft_count,
            claim_count=len(draft.claims),
            answer_scope=draft.answer_scope,
            repair_instructions=repair_instructions,
        )
        return {
            "agent_steps": next_steps,
            "draft": draft,
            "draft_count": draft_count,
            "repair_instructions": [],
        }

    def critic_node(state: AgentState) -> dict[str, object]:
        next_steps: int = state["agent_steps"] + 1
        critique = critique_draft(state["draft"], state["citations"])
        logger.info(
            "agent_node",
            node="critic",
            sufficient=critique.sufficient,
            agent_steps=next_steps,
            defects=critique.defects,
            repair_instructions=critique.repair_instructions,
        )
        return {"agent_steps": next_steps, "critique": critique}

    def judge_node(state: AgentState) -> dict[str, object]:
        next_steps: int = state["agent_steps"] + 1
        judge = judge_draft(state["draft"], state["critique"], state["citations"])
        logger.info(
            "agent_node",
            node="judge",
            verdict=judge.verdict,
            agent_steps=next_steps,
            citation_ids=judge.citation_ids,
            revision_instructions=judge.revision_instructions,
            abstention_reason=judge.abstention_reason,
        )
        return {"agent_steps": next_steps, "judge": judge}

    def safe_abstention_node(state: AgentState) -> dict[str, object]:
        reason: str = state.get("terminal_reason", "evidence_insufficient")
        return {
            "final_answer": _safe_abstention(reason),
            "final_citation_ids": [],
            "terminal_reason": reason,
        }

    def route_after_intent(state: AgentState) -> Literal["direct", "facts", "safe"]:
        if state["agent_steps"] >= MAX_AGENT_STEPS:
            return "safe"
        if state["intent"].intent == "legal_question":
            return "facts"
        return "direct"

    def route_after_critic(state: AgentState) -> Literal["advocate", "judge", "safe"]:
        critique = state["critique"]
        if critique.sufficient:
            if state["agent_steps"] >= MAX_AGENT_STEPS:
                return "safe"
            return "judge"
        if (
            state["draft_count"] < MAX_DRAFTS
            and state["critic_revision_count"] < MAX_CRITIC_REVISIONS
            and state["agent_steps"] < MAX_AGENT_STEPS
        ):
            return "advocate"
        if state["agent_steps"] < MAX_AGENT_STEPS and _has_grounded_claim(state):
            return "judge"
        return "safe"

    def route_after_judge(state: AgentState) -> Literal["advocate", "end", "safe"]:
        judge = state["judge"]
        if (
            judge.verdict == "accept"
            and judge.final_answer
            and _citation_ids_exist(state)
        ):
            return "end"
        if (
            judge.verdict == "revise"
            and state["draft_count"] < MAX_DRAFTS
            and state["judge_revision_count"] < MAX_JUDGE_REVISIONS
            and state["agent_steps"] < MAX_AGENT_STEPS
        ):
            return "advocate"
        return "safe"

    def prepare_critic_revision(state: AgentState) -> dict[str, object]:
        critique = state["critique"]
        citations: list[dict[str, object]] = _retrieve_citations(
            retrieval,
            state["english_query"],
            EXPANDED_RETRIEVAL_TOP_K,
            "critic_revision",
        )
        return {
            "critic_revision_count": state["critic_revision_count"] + 1,
            "repair_instructions": critique.repair_instructions,
            "citations": citations,
        }

    def prepare_judge_revision(state: AgentState) -> dict[str, object]:
        judge = state["judge"]
        return {
            "judge_revision_count": state["judge_revision_count"] + 1,
            "repair_instructions": judge.revision_instructions,
        }

    graph = StateGraph(cast(type[BaseModel], AgentState))
    graph.add_node("intent", intent_node)
    graph.add_node("direct", direct_response_node)
    graph.add_node("facts", fact_node)
    graph.add_node("retrieval", retrieval_node)
    graph.add_node("advocate", advocate_node)
    graph.add_node("critic", critic_node)
    graph.add_node("judge", judge_node)
    graph.add_node("critic_revision", prepare_critic_revision)
    graph.add_node("judge_revision", prepare_judge_revision)
    graph.add_node("safe", safe_abstention_node)
    graph.add_edge(START, "intent")
    graph.add_conditional_edges(
        "intent",
        route_after_intent,
        {"direct": "direct", "facts": "facts", "safe": "safe"},
    )
    graph.add_edge("direct", END)
    graph.add_edge("facts", "retrieval")
    graph.add_edge("retrieval", "advocate")
    graph.add_edge("advocate", "critic")
    graph.add_conditional_edges(
        "critic",
        route_after_critic,
        {"advocate": "critic_revision", "judge": "judge", "safe": "safe"},
    )
    graph.add_edge("critic_revision", "advocate")
    graph.add_conditional_edges(
        "judge",
        route_after_judge,
        {"advocate": "judge_revision", "end": END, "safe": "safe"},
    )
    graph.add_edge("judge_revision", "advocate")
    graph.add_edge("safe", END)
    return graph.compile()


def _initial_state(english_query: str, session_id: str) -> AgentState:
    return {
        "english_query": english_query,
        "session_id": session_id,
        "agent_steps": 0,
        "draft_count": 0,
        "critic_revision_count": 0,
        "judge_revision_count": 0,
    }


def _node_detail(node: AgentNodeId, delta: dict[str, object]) -> str | None:
    if node == "intent":
        decision = delta.get("intent")
        if isinstance(decision, IntentDecision):
            return f"Classified as {decision.intent}"
    if node == "direct":
        return "Prepared direct response"
    if node == "facts":
        return "Extracted case facts"
    if node == "retrieval":
        citations = delta.get("citations")
        if isinstance(citations, list):
            return f"Retrieved {len(citations)} citations"
    if node == "advocate":
        draft_count = delta.get("draft_count")
        if isinstance(draft_count, int):
            return f"Prepared draft {draft_count}"
    if node == "critic":
        critique = delta.get("critique")
        if isinstance(critique, CritiqueDecision):
            return "Evidence sufficient" if critique.sufficient else "Revision required"
    if node == "critic_revision":
        revision_count = delta.get("critic_revision_count")
        citations = delta.get("citations")
        if isinstance(revision_count, int):
            citation_count: int = len(citations) if isinstance(citations, list) else 0
            return (
                f"Prepared critic revision {revision_count} with "
                f"{citation_count} citations"
            )
    if node == "judge":
        judge = delta.get("judge")
        if isinstance(judge, JudgeDecision):
            return f"Verdict: {judge.verdict}"
    if node == "judge_revision":
        revision_count = delta.get("judge_revision_count")
        if isinstance(revision_count, int):
            return f"Prepared judge revision {revision_count}"
    if node == "safe":
        return "Prepared safe response"
    return None


def _outcome_from_state(
    output: AgentState,
    session_id: str,
    memory: Memory,
) -> AgentGraphOutcome:
    answer: str = output.get("final_answer", "")
    citation_ids: set[str] = set(output.get("final_citation_ids", []))
    judge = output.get("judge")
    terminal_reason: str = output.get("terminal_reason", "accepted")
    if judge and judge.verdict == "accept" and terminal_reason == "accepted":
        answer = judge.final_answer or answer
        citation_ids = _resolved_judge_citation_ids(output)
    citations: list[dict[str, object]] = [
        citation
        for citation in output.get("citations", [])
        if str(citation.get("citation_string")) in citation_ids
    ]
    memory.add_turn(session_id, "assistant", answer)
    return AgentGraphOutcome(
        answer=answer,
        citations=citations,
        terminal_reason=terminal_reason,
    )


def run_agent_graph(
    english_query: str,
    session_id: str,
    memory: Memory,
    retrieval: RetrievalAdapter,
) -> AgentGraphOutcome:
    memory.ensure_session(session_id)
    memory.add_turn(session_id, "user", english_query)
    graph = build_agent_graph(memory, retrieval)
    initial_state = _initial_state(english_query, session_id)
    output = cast(AgentState, graph.invoke(initial_state))
    return _outcome_from_state(output, session_id, memory)


async def stream_agent_graph(
    english_query: str,
    session_id: str,
    memory: Memory,
    retrieval: RetrievalAdapter,
) -> AsyncIterator[AgentGraphStreamItem]:
    memory.ensure_session(session_id)
    memory.add_turn(session_id, "user", english_query)
    graph = build_agent_graph(memory, retrieval)
    output = _initial_state(english_query, session_id)
    async for stream_event in graph.astream(
        output,
        stream_mode="tasks",
        version="v2",
    ):
        event_data = cast(dict[str, object], stream_event)
        task_data = cast(dict[str, object], event_data.get("data", {}))
        node_name = str(task_data.get("name", ""))
        if node_name not in AGENT_NODE_IDS:
            continue
        node = cast(AgentNodeId, node_name)
        if "input" in task_data:
            yield AgentNodeEvent(event="agent_start", node=node)
            continue
        if task_data.get("error") is not None:
            raise RuntimeError(str(task_data["error"]))
        result = task_data.get("result")
        if isinstance(result, dict):
            delta = cast(dict[str, object], result)
            output.update(cast(AgentState, delta))
            yield AgentNodeEvent(
                event="agent_done",
                node=node,
                detail=_node_detail(node, delta),
            )
    yield _outcome_from_state(output, session_id, memory)
