"""
Result Merger — deduplicates evidence, resolves conflicts,
ranks sources, and produces a unified final response.
"""
from __future__ import annotations

from app.schemas.query import EvidenceItem, SlotResult
from app.services.ai_models.base import BaseAIModel, GenerationConfig

SYNTHESIS_PROMPT = """You are an expert AI synthesizer. Multiple AI pipelines have analyzed
a query and produced answers. Synthesize these into one authoritative, accurate response.

Original Query: {query}

Pipeline Answers:
{answers}

Supporting Evidence:
{evidence}

Instructions:
1. Identify consensus facts across answers
2. Flag and note any conflicting information
3. Produce a comprehensive, accurate final answer
4. Provide a brief reasoning summary
5. Assess potential risks or caveats
6. Suggest 2-3 alternative angles or follow-up questions

Format your response as:
FINAL_ANSWER: <answer>
REASONING: <one paragraph>
RISK_ANALYSIS: <brief risk/caveat assessment>
ALTERNATIVES: <alternative 1> | <alternative 2> | <alternative 3>
"""


class ResponseMerger:
    def __init__(self, synthesis_model: BaseAIModel) -> None:
        self._model = synthesis_model

    def deduplicate_evidence(self, results: list[SlotResult]) -> list[EvidenceItem]:
        """Remove near-duplicate evidence items across all slot results."""
        seen: set[str] = set()
        unique: list[EvidenceItem] = []
        for result in results:
            for ev in result.evidence:
                key = ev.content[:100].strip().lower()
                if key not in seen:
                    seen.add(key)
                    unique.append(ev)
        # Sort by relevance score descending
        unique.sort(key=lambda e: e.relevance_score, reverse=True)
        return unique

    def rank_results(self, results: list[SlotResult]) -> list[SlotResult]:
        """Sort slot results by confidence descending."""
        return sorted(results, key=lambda r: r.confidence, reverse=True)

    async def synthesize(
        self,
        query: str,
        results: list[SlotResult],
        web_evidence: list[EvidenceItem] | None = None,
    ) -> dict:
        """
        Generate a unified answer from all slot results.
        Returns a dict with final_answer, reasoning, risk_analysis, alternatives.
        """
        ranked = self.rank_results(results)
        all_evidence = self.deduplicate_evidence(ranked)
        if web_evidence:
            all_evidence = web_evidence + all_evidence

        answers_text = "\n\n".join(
            f"Pipeline {r.slot_number} ({r.model_name} + {r.rag_type}), "
            f"confidence={r.confidence:.2f}:\n{r.answer}"
            for r in ranked
        )
        evidence_text = "\n\n".join(
            f"[{e.source}] {e.content[:300]}"
            for e in all_evidence[:10]
        )

        prompt = SYNTHESIS_PROMPT.format(
            query=query,
            answers=answers_text,
            evidence=evidence_text,
        )
        synthesis = await self._model.generate(
            prompt,
            GenerationConfig(temperature=0.3, max_tokens=2048),
        )
        return self._parse_synthesis(synthesis.content, all_evidence)

    @staticmethod
    def _parse_synthesis(content: str, evidence: list[EvidenceItem]) -> dict:
        lines = content.strip().splitlines()
        parsed: dict = {
            "final_answer": content,
            "reasoning_summary": "",
            "risk_analysis": "",
            "alternative_suggestions": [],
            "evidence": evidence,
        }
        for line in lines:
            if line.startswith("FINAL_ANSWER:"):
                parsed["final_answer"] = line[13:].strip()
            elif line.startswith("REASONING:"):
                parsed["reasoning_summary"] = line[10:].strip()
            elif line.startswith("RISK_ANALYSIS:"):
                parsed["risk_analysis"] = line[14:].strip()
            elif line.startswith("ALTERNATIVES:"):
                alts = line[13:].strip()
                parsed["alternative_suggestions"] = [
                    a.strip() for a in alts.split("|") if a.strip()
                ]
        return parsed
