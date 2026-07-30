from collections.abc import AsyncIterator
from pathlib import Path
from typing import cast

import orjson
import pytest
from pytest import MonkeyPatch

from src.core.api_errors import PipelineError
from src.core.memory import Memory
from src.modules.legal_notice.features.analyze import graph, logic
from src.modules.legal_notice.features.analyze.graph import (
    AgentGraphOutcome,
    AgentNodeEvent,
    stream_agent_graph,
)
from src.modules.legal_notice.features.analyze.state import (
    CaseFacts,
    CritiqueDecision,
    JudgeDecision,
    LegalClaim,
    LegalDraft,
)
from src.modules.legal_notice.implementations.retrieval_adapter import RetrievalAdapter


class StubRetrieval:
    def __init__(self) -> None:
        self.top_k_values: list[int | None] = []

    def retrieve(
        self,
        english_query: str,
        top_k: int | None = None,
    ) -> list[dict[str, object]]:
        self.top_k_values.append(top_k)
        return [
            {
                "chunk_id": "ni_act_1881_s138",
                "act": "Negotiable Instruments Act, 1881",
                "citation_string": "Section 138, Negotiable Instruments Act, 1881",
                "content": "A cheque dishonour notice must satisfy the statutory conditions.",
                "score": 1.0,
            }
        ]


def retrieval_stub() -> RetrievalAdapter:
    return cast(RetrievalAdapter, StubRetrieval())


def decode_sse(chunk: bytes) -> tuple[str, dict[str, object]]:
    event_line, data_line = chunk.decode().strip().splitlines()
    return event_line.removeprefix("event: "), cast(
        dict[str, object], orjson.loads(data_line.removeprefix("data: "))
    )


async def collect_graph_items(
    query: str,
    session_id: str,
    database_path: Path,
) -> list[AgentNodeEvent | AgentGraphOutcome]:
    return [
        item
        async for item in stream_agent_graph(
            query,
            session_id,
            Memory(database_path),
            retrieval_stub(),
        )
    ]


@pytest.mark.asyncio
async def test_greeting_stream_reports_actual_direct_path(tmp_path: Path) -> None:
    items = await collect_graph_items("Hi", "greeting", tmp_path / "greeting.sqlite")
    node_events = [item for item in items if isinstance(item, AgentNodeEvent)]
    assert [(item.event, item.node) for item in node_events] == [
        ("agent_start", "intent"),
        ("agent_done", "intent"),
        ("agent_start", "direct"),
        ("agent_done", "direct"),
    ]
    outcome = items[-1]
    assert isinstance(outcome, AgentGraphOutcome)
    assert outcome.terminal_reason == "greeting"
    assert outcome.citations == []


@pytest.mark.asyncio
async def test_immediate_threat_stream_skips_retrieval(tmp_path: Path) -> None:
    items = await collect_graph_items(
        "Someone is outside my house and threatening to kill me.",
        "urgent-safety",
        tmp_path / "urgent.sqlite",
    )
    node_events = [item for item in items if isinstance(item, AgentNodeEvent)]
    assert [(item.event, item.node) for item in node_events] == [
        ("agent_start", "intent"),
        ("agent_done", "intent"),
        ("agent_start", "direct"),
        ("agent_done", "direct"),
    ]
    outcome = items[-1]
    assert isinstance(outcome, AgentGraphOutcome)
    assert outcome.terminal_reason == "urgent_safety"
    assert outcome.citations == []


def test_threat_with_loan_and_payment_demand_routes_to_urgent_legal_reasoning() -> None:
    decision = graph.classify_intent(
        "A lender is threatening to kill me unless I pay Rs 50,000 for my loan.",
        "",
    )
    assert decision.intent == "legal_question"
    assert decision.needs_retrieval is True
    assert decision.urgency == "urgent"


@pytest.mark.asyncio
async def test_legal_stream_reports_critic_revision_path(
    tmp_path: Path,
    monkeypatch: MonkeyPatch,
) -> None:
    critique_count: int = 0

    def extract_case_facts(english_query: str) -> CaseFacts:
        return CaseFacts(loan_amount="Rs 50,000", threat_type="Section 138 notice")

    def draft_legal_answer(
        english_query: str,
        facts: CaseFacts,
        recent_history: str,
        citations: list[dict[str, object]],
        repair_instructions: list[str],
    ) -> LegalDraft:
        return LegalDraft(
            draft_answer="Review the notice deadlines. [1]",
            claims=[
                LegalClaim(
                    claim="The statutory notice deadlines must be checked.",
                    citation_ids=["Section 138, Negotiable Instruments Act, 1881"],
                    evidence_strength="direct",
                )
            ],
            answer_scope="Section 138 notice",
        )

    def critique_draft(
        draft: LegalDraft,
        citations: list[dict[str, object]],
    ) -> CritiqueDecision:
        nonlocal critique_count
        critique_count += 1
        if critique_count == 1:
            return CritiqueDecision(
                sufficient=False,
                defects=["Add the payment deadline."],
                repair_instructions=["State the 15-day payment deadline."],
            )
        return CritiqueDecision(sufficient=True)

    def judge_draft(
        draft: LegalDraft,
        critique: CritiqueDecision,
        citations: list[dict[str, object]],
    ) -> JudgeDecision:
        return JudgeDecision(
            verdict="accept",
            final_answer="Review the notice and the 15-day payment deadline. [1]",
            citation_ids=["Section 138, Negotiable Instruments Act, 1881"],
        )

    monkeypatch.setattr(graph, "extract_case_facts", extract_case_facts)
    monkeypatch.setattr(graph, "draft_legal_answer", draft_legal_answer)
    monkeypatch.setattr(graph, "critique_draft", critique_draft)
    monkeypatch.setattr(graph, "judge_draft", judge_draft)

    items = await collect_graph_items(
        "I received a legal notice under Section 138 for a dishonoured cheque.",
        "legal-revision",
        tmp_path / "legal.sqlite",
    )
    completed_nodes = [
        item.node
        for item in items
        if isinstance(item, AgentNodeEvent) and item.event == "agent_done"
    ]
    assert completed_nodes == [
        "intent",
        "facts",
        "retrieval",
        "advocate",
        "critic",
        "critic_revision",
        "advocate",
        "critic",
        "judge",
    ]
    outcome = items[-1]
    assert isinstance(outcome, AgentGraphOutcome)
    assert outcome.answer == "Review the notice and the 15-day payment deadline. [1]"
    assert len(outcome.citations) == 1


@pytest.mark.asyncio
async def test_legal_stream_releases_grounded_subset_after_critic_rejection(
    tmp_path: Path,
    monkeypatch: MonkeyPatch,
) -> None:
    def extract_case_facts(english_query: str) -> CaseFacts:
        return CaseFacts(loan_amount="Rs 10,000", threat_type="midnight demand")

    def draft_legal_answer(
        english_query: str,
        facts: CaseFacts,
        recent_history: str,
        citations: list[dict[str, object]],
        repair_instructions: list[str],
    ) -> LegalDraft:
        return LegalDraft(
            draft_answer="The recovery agent must be identified before contact.",
            claims=[
                LegalClaim(
                    claim="The recovery agent must be identified before contact.",
                    citation_ids=["ni_act_1881_s138"],
                    evidence_strength="contextual",
                )
            ],
            missing_information=["Whether the caller is an assigned recovery agent"],
            answer_scope="qualified recovery guidance",
        )

    def critique_draft(
        draft: LegalDraft,
        citations: list[dict[str, object]],
    ) -> CritiqueDecision:
        return CritiqueDecision(
            sufficient=False,
            defects=["Remove the unsupported police-procedure conclusion."],
            repair_instructions=["Release only the supported recovery point."],
        )

    def judge_draft(
        draft: LegalDraft,
        critique: CritiqueDecision,
        citations: list[dict[str, object]],
    ) -> JudgeDecision:
        return JudgeDecision(
            verdict="accept",
            final_answer="The supplied excerpt supports this recovery point. [1]",
            citation_ids=["Section 138, Negotiable Instruments Act, 1881"],
        )

    monkeypatch.setattr(graph, "extract_case_facts", extract_case_facts)
    monkeypatch.setattr(graph, "draft_legal_answer", draft_legal_answer)
    monkeypatch.setattr(graph, "critique_draft", critique_draft)
    monkeypatch.setattr(graph, "judge_draft", judge_draft)

    items = await collect_graph_items(
        "A lender sent a legal notice and demands that I go to a police station now.",
        "grounded-subset",
        tmp_path / "grounded-subset.sqlite",
    )
    completed_nodes = [
        item.node
        for item in items
        if isinstance(item, AgentNodeEvent) and item.event == "agent_done"
    ]
    assert completed_nodes == [
        "intent",
        "facts",
        "retrieval",
        "advocate",
        "critic",
        "critic_revision",
        "advocate",
        "critic",
        "judge",
    ]
    outcome = items[-1]
    assert isinstance(outcome, AgentGraphOutcome)
    assert outcome.answer == "The supplied excerpt supports this recovery point. [1]"
    assert len(outcome.citations) == 1


def test_retrieval_query_removes_numeric_noise_and_adds_recovery_terms() -> None:
    query = graph._retrieval_query(
        "I borrowed 10,000 rupees at 1% interest and the lender contacted me."
    )
    assert "10,000" not in query
    assert "1%" not in query
    assert "recovery agent" in query
    assert "APR" in query


def test_threat_query_adds_extortion_retrieval_terms() -> None:
    query = graph._retrieval_query(
        "A lender threatens to kill me unless I pay Rs 50,000."
    )
    assert "BNS extortion" in query
    assert "fear injury death" in query


def test_rate_only_question_routes_to_legal_reasoning_without_amount() -> None:
    decision = graph.classify_intent(
        "Someone offered to lend me money at 1% interest per day. Kya sahi rahega?",
        "",
    )
    assert decision.intent == "legal_question"
    assert decision.needs_retrieval is True


def test_retrieval_logs_every_ranked_chunk(monkeypatch: MonkeyPatch) -> None:
    retrieval = StubRetrieval()
    log_events: list[tuple[str, dict[str, object]]] = []

    def capture_log(event: str, **values: object) -> None:
        log_events.append((event, values))

    monkeypatch.setattr(graph.logger, "info", capture_log)
    citations = graph._retrieve_citations(
        cast(RetrievalAdapter, retrieval),
        "I received a legal notice for my loan.",
        5,
        "initial",
    )

    assert len(citations) == 1
    query_event = next(
        values for event, values in log_events if event == "retrieval_query"
    )
    chunk_event = next(
        values for event, values in log_events if event == "retrieved_chunk"
    )
    assert query_event["english_query"] == "I received a legal notice for my loan."
    assert query_event["top_k"] == 5
    assert chunk_event["rank"] == 1
    assert chunk_event["score"] == 1.0
    assert chunk_event["content"] == (
        "A cheque dishonour notice must satisfy the statutory conditions."
    )


@pytest.mark.asyncio
async def test_critic_revision_expands_retrieval_from_five_to_ten(
    tmp_path: Path,
    monkeypatch: MonkeyPatch,
) -> None:
    retrieval = StubRetrieval()

    def extract_case_facts(english_query: str) -> CaseFacts:
        return CaseFacts(loan_amount="Rs 10,000")

    def draft_legal_answer(
        english_query: str,
        facts: CaseFacts,
        recent_history: str,
        citations: list[dict[str, object]],
        repair_instructions: list[str],
    ) -> LegalDraft:
        return LegalDraft(draft_answer="Unresolved", claims=[], answer_scope="test")

    def critique_draft(
        draft: LegalDraft,
        citations: list[dict[str, object]],
    ) -> CritiqueDecision:
        return CritiqueDecision(
            sufficient=False,
            repair_instructions=["Retrieve more evidence."],
        )

    monkeypatch.setattr(graph, "extract_case_facts", extract_case_facts)
    monkeypatch.setattr(graph, "draft_legal_answer", draft_legal_answer)
    monkeypatch.setattr(graph, "critique_draft", critique_draft)

    items = [
        item
        async for item in stream_agent_graph(
            "I received a legal notice for my loan.",
            "expanded-retrieval",
            Memory(tmp_path / "expanded-retrieval.sqlite"),
            cast(RetrievalAdapter, retrieval),
        )
    ]
    assert isinstance(items[-1], AgentGraphOutcome)
    assert retrieval.top_k_values == [5, 10]


@pytest.mark.asyncio
async def test_text_stream_ends_with_unchanged_result_shape(
    tmp_path: Path,
    monkeypatch: MonkeyPatch,
) -> None:
    monkeypatch.setattr(logic.sarvam, "speak", lambda text, language: b"audio")
    logic.cached_simple_reply.cache_clear()
    chunks = [
        chunk
        async for chunk in logic.analyze_text_stream(
            query="Hi",
            session_id="text-result",
            memory=Memory(tmp_path / "result.sqlite"),
            retrieval=retrieval_stub(),
            target_lang_code="en-IN",
            source_lang_code="en-IN",
        )
    ]
    events = [decode_sse(chunk) for chunk in chunks]
    assert [event for event, payload in events] == [
        "agent_start",
        "agent_done",
        "agent_start",
        "agent_done",
        "result",
    ]
    result = events[-1][1]
    assert set(result) == {"summary_card", "citations", "advice"}
    advice = cast(dict[str, object], result["advice"])
    assert advice["audio_payload_b64"] == "YXVkaW8="


@pytest.mark.asyncio
async def test_text_stream_converts_input_failure_to_error_event(
    tmp_path: Path,
    monkeypatch: MonkeyPatch,
) -> None:
    def fail_translation(
        text: str,
        target_lang_code: str,
        source_lang_code: str = "en-IN",
    ) -> str:
        raise PipelineError("translation unavailable", stage="translate_text")

    monkeypatch.setattr(logic.sarvam, "translate_text", fail_translation)
    stream: AsyncIterator[bytes] = logic.analyze_text_stream(
        query="ನಮಸ್ಕಾರ",
        session_id="text-error",
        memory=Memory(tmp_path / "error.sqlite"),
        retrieval=retrieval_stub(),
        target_lang_code="kn-IN",
        source_lang_code="kn-IN",
    )
    events = [decode_sse(chunk) async for chunk in stream]
    assert events == [
        (
            "error",
            {
                "stage": "translate_text",
                "message_user": "कुछ गड़बड़ हो गई, दोबारा कोशिश करें। / Something went wrong, please try again.",
            },
        )
    ]
