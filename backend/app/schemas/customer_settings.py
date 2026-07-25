"""Pydantic schemas for customer-owned provider and storage settings."""
from __future__ import annotations

from pydantic import BaseModel


class CustomerSettingsIn(BaseModel):
    openai_api_key: str = ""
    gemini_api_key: str = ""
    anthropic_api_key: str = ""
    groq_api_key: str = ""
    nvidia_nim_api_key: str = ""
    huggingface_api_key: str = ""
    tavily_api_key: str = ""
    qdrant_host: str = ""
    qdrant_port: str = ""
    qdrant_api_key: str = ""
    neo4j_uri: str = ""
    neo4j_user: str = ""
    neo4j_password: str = ""


class CustomerSettingsOut(CustomerSettingsIn):
    id: str
    user_id: str

    model_config = {"from_attributes": True}
