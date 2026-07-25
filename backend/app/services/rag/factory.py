"""
RAG Pipeline Factory — instantiates the correct RAG from a slot config.
"""
from __future__ import annotations

from app.core.exceptions import SlotConfigurationError
from app.models.customer_settings import CustomerSettings
from app.models.slot import Slot
from app.services.ai_models.base import BaseAIModel
from app.services.rag.base import BaseRAGPipeline, RAGConfig


def _customer_collection(slot: Slot, user_id: str | None) -> str:
    if slot.vector_collection:
        return slot.vector_collection
    if user_id:
        safe_user = user_id.replace("-", "_")
        return f"user_{safe_user}_slot_{slot.slot_number}"
    return f"slot_{slot.slot_number}"


def _qdrant_config(customer_settings: CustomerSettings | None) -> dict:
    if not customer_settings:
        return {}
    return {
        "qdrant_host": customer_settings.qdrant_host,
        "qdrant_port": customer_settings.qdrant_port,
        "qdrant_api_key": customer_settings.qdrant_api_key,
    }


def create_rag_config_from_slot(
    slot: Slot,
    user_id: str | None = None,
    customer_settings: CustomerSettings | None = None,
) -> RAGConfig:
    return RAGConfig(
        top_k=slot.top_k,
        chunk_size=slot.chunk_size,
        chunk_overlap=slot.chunk_overlap,
        temperature=slot.temperature,
        top_p=slot.top_p,
        max_tokens=slot.max_tokens,
        system_prompt=slot.system_prompt,
        prompt_template=slot.prompt_template,
        vector_collection=_customer_collection(slot, user_id),
        extra={**(slot.extra_config or {}), "qdrant_config": _qdrant_config(customer_settings)},
    )


def create_rag_from_slot(
    slot: Slot,
    model: BaseAIModel,
    user_id: str | None = None,
    customer_settings: CustomerSettings | None = None,
) -> BaseRAGPipeline:
    config = create_rag_config_from_slot(slot, user_id, customer_settings)
    rag_type = slot.rag_type.lower()

    if rag_type == "hybrid":
        from app.services.rag.hybrid_rag import HybridRAG
        return HybridRAG(model, config)

    if rag_type == "corrective":
        from app.services.rag.corrective_rag import CorrectiveRAG
        return CorrectiveRAG(model, config)

    if rag_type == "adaptive":
        from app.services.rag.adaptive_rag import AdaptiveRAG
        return AdaptiveRAG(model, config)

    if rag_type == "self_rag":
        from app.services.rag.self_rag import SelfRAG
        return SelfRAG(model, config)

    if rag_type == "multi_hop":
        from app.services.rag.multi_hop_rag import MultiHopRAG
        return MultiHopRAG(model, config)

    if rag_type == "graph":
        from app.services.rag.graph_rag import GraphRAG
        return GraphRAG(model, config)

    if rag_type == "planning_agentic":
        from app.services.rag.planning_agentic import PlanningAgenticRAG
        return PlanningAgenticRAG(model, config)

    if rag_type == "hierarchical":
        from app.services.rag.remaining_rags import HierarchicalRAG
        return HierarchicalRAG(model, config)

    if rag_type == "sql":
        from app.services.rag.remaining_rags import SQLRAG
        return SQLRAG(model, config)

    if rag_type == "multi_source":
        from app.services.rag.remaining_rags import MultiSourceRAG
        return MultiSourceRAG(model, config)

    if rag_type == "web":
        from app.services.rag.remaining_rags import WebRAG
        return WebRAG(model, config)

    if rag_type == "multimodal":
        from app.services.rag.remaining_rags import MultimodalRAG
        return MultimodalRAG(model, config)

    raise SlotConfigurationError(
        f"Unknown RAG type '{rag_type}'. Supported: hybrid, corrective, adaptive, "
        "self_rag, multi_hop, graph, planning_agentic, hierarchical, sql, "
        "multi_source, web, multimodal"
    )


SUPPORTED_RAG_TYPES: list[str] = [
    "hybrid", "corrective", "adaptive", "self_rag", "multi_hop",
    "graph", "planning_agentic", "hierarchical", "sql",
    "multi_source", "web", "multimodal",
]
