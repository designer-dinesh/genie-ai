"""
Planning Agentic RAG — uses LangGraph to create a planning loop
where the agent decides what tools to call and iterates until confident.
"""
from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from app.core.logging import get_logger
from app.schemas.query import EvidenceItem
from app.services.ai_models.base import GenerationConfig
from app.services.rag.base import BaseRAGPipeline, RAGConfig, RAGResult
from app.services.retrieval.hybrid_retriever import HybridRetriever

logger = get_logger(__name__)

PLAN_PROMPT = """You are a planning agent. Create a step-by-step plan to answer the question.
Each step should be either RETRIEVE(query) or REASON(instruction).
Return the plan as numbered steps.

Question: {query}
Plan:"""

FINAL_PROMPT = """Using the gathered information below, provide the final answer.

Question: {query}
Gathered Information:
{gathered}

Final Answer:"""


class AgentState(TypedDict):
    query: str
    plan: list[str]
    step_index: int
    gathered: list[str]
    evidence: list[EvidenceItem]
    final_answer: str
    tokens_used: int
    done: bool


class PlanningAgenticRAG(BaseRAGPipeline):
    rag_type = "planning_agentic"

    def __init__(self, model, config: RAGConfig) -> None:
        super().__init__(model, config)
        self._retriever = HybridRetriever(
            collection=config.vector_collection, top_k=config.top_k
        )
        self._graph = self._build_graph()

    def _build_graph(self) -> Any:
        graph = StateGraph(AgentState)
        graph.add_node("plan", self._plan_node)
        graph.add_node("execute_step", self._execute_step_node)
        graph.add_node("finalize", self._finalize_node)
        graph.set_entry_point("plan")
        graph.add_edge("plan", "execute_step")
        graph.add_conditional_edges(
            "execute_step",
            lambda s: "finalize" if s["done"] or s["step_index"] >= len(s["plan"]) else "execute_step",
        )
        graph.add_edge("finalize", END)
        return graph.compile()

    async def _plan_node(self, state: AgentState) -> AgentState:
        result = await self._model.generate(
            PLAN_PROMPT.format(query=state["query"]),
            GenerationConfig(temperature=0.3, max_tokens=400),
        )
        steps = [
            line.strip().lstrip("0123456789.-) ")
            for line in result.content.splitlines()
            if line.strip()
        ]
        state["plan"] = steps[:5]
        state["step_index"] = 0
        state["tokens_used"] = state.get("tokens_used", 0) + result.total_tokens
        return state

    async def _execute_step_node(self, state: AgentState) -> AgentState:
        idx = state["step_index"]
        if idx >= len(state["plan"]):
            state["done"] = True
            return state

        step = state["plan"][idx]
        gathered = state.get("gathered", [])
        evidence = state.get("evidence", [])

        if step.upper().startswith("RETRIEVE"):
            sub_query = step[8:].strip("() ")
            docs = await self._retriever.retrieve(sub_query or state["query"])
            for d in docs:
                gathered.append(d["content"])
                evidence.append(
                    EvidenceItem(
                        content=d["content"],
                        source=d["source"],
                        source_type="document",
                        relevance_score=d.get("score", 0.0),
                    )
                )
        else:
            # REASON step
            ctx = "\n".join(gathered[-3:])
            result = await self._model.generate(
                f"Context:\n{ctx}\n\nTask: {step}\nResult:",
                GenerationConfig(temperature=0.5, max_tokens=300),
            )
            gathered.append(result.content)
            state["tokens_used"] = state.get("tokens_used", 0) + result.total_tokens

        state["gathered"] = gathered
        state["evidence"] = evidence
        state["step_index"] = idx + 1
        state["done"] = False
        return state

    async def _finalize_node(self, state: AgentState) -> AgentState:
        gathered_text = "\n\n".join(state.get("gathered", [])[:6])
        result = await self._model.generate(
            FINAL_PROMPT.format(query=state["query"], gathered=gathered_text),
            GenerationConfig(
                temperature=self._config.temperature,
                top_p=self._config.top_p,
                max_tokens=self._config.max_tokens,
                system_prompt=self._config.system_prompt,
            ),
        )
        state["final_answer"] = result.content
        state["tokens_used"] = state.get("tokens_used", 0) + result.total_tokens
        return state

    async def run(self, query: str) -> RAGResult:
        logger.info("PlanningAgenticRAG.run", query=query[:80])
        initial_state: AgentState = {
            "query": query, "plan": [], "step_index": 0,
            "gathered": [], "evidence": [], "final_answer": "",
            "tokens_used": 0, "done": False,
        }
        final_state = await self._graph.ainvoke(initial_state)
        evidence = final_state.get("evidence", [])
        answer = final_state.get("final_answer", "")
        confidence = self._estimate_confidence(answer, evidence)
        return RAGResult(
            answer=answer,
            confidence=confidence,
            reasoning=f"Planning Agentic RAG: {len(final_state.get('plan', []))} steps executed.",
            evidence=evidence,
            tokens_used=final_state.get("tokens_used", 0),
        )
