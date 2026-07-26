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
from src.modules.legal_notice.features.analyze.state import AgentState, CaseFacts
from src.modules.legal_notice.implementations.retrieval_adapter import RetrievalAdapter

logger = get_logger(__name__)

MAX_AGENT_STEPS: int = 8
MAX_DRAFTS: int = 2
MAX_CRITIC_REVISIONS: int = 1
MAX_JUDGE_REVISIONS: int = 1


@dataclass(frozen=True)
class AgentGraphOutcome:
    answer: str
    citations: list[dict[str, object]]
    terminal_reason: str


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


def _citation_ids_exist(state: AgentState) -> bool:
    judge = state.get("judge")
    if judge is None:
        return False
    available_ids: set[str] = {
        str(citation["citation_string"])
        for citation in state.get("citations", [])
        if "citation_string" in citation
    }
    return bool(judge.citation_ids) and set(judge.citation_ids).issubset(available_ids)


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
        citations: list[dict[str, object]] = retrieval.retrieve(state["english_query"])
        logger.info("agent_node", node="retrieval", citation_count=len(citations))
        return {"citations": citations}

    def advocate_node(state: AgentState) -> dict[str, object]:
        next_steps: int = state["agent_steps"] + 1
        facts: CaseFacts = state["facts"]
        draft = draft_legal_answer(
            state["english_query"],
            facts,
            _history(memory, state["session_id"]),
            state["citations"],
            state.get("repair_instructions", []),
        )
        draft_count: int = state["draft_count"] + 1
        logger.info(
            "agent_node",
            node="advocate",
            agent_steps=next_steps,
            draft_count=draft_count,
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
        return {
            "critic_revision_count": state["critic_revision_count"] + 1,
            "repair_instructions": critique.repair_instructions,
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


def run_agent_graph(
    english_query: str,
    session_id: str,
    memory: Memory,
    retrieval: RetrievalAdapter,
) -> AgentGraphOutcome:
    memory.ensure_session(session_id)
    memory.add_turn(session_id, "user", english_query)
    graph = build_agent_graph(memory, retrieval)
    initial_state: AgentState = {
        "english_query": english_query,
        "session_id": session_id,
        "agent_steps": 0,
        "draft_count": 0,
        "critic_revision_count": 0,
        "judge_revision_count": 0,
    }
    output = cast(AgentState, graph.invoke(initial_state))
    answer: str = output["final_answer"]
    citation_ids: set[str] = set(output.get("final_citation_ids", []))
    if output.get("judge") and output["judge"].verdict == "accept":
        answer = output["judge"].final_answer or answer
        citation_ids = set(output["judge"].citation_ids)
    citations: list[dict[str, object]] = [
        citation
        for citation in output.get("citations", [])
        if str(citation.get("citation_string")) in citation_ids
    ]
    memory.add_turn(session_id, "assistant", answer)
    return AgentGraphOutcome(
        answer=answer,
        citations=citations,
        terminal_reason=output.get("terminal_reason", "accepted"),
    )
