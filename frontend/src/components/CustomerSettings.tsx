"use client";

import React, { useCallback, useEffect, useState } from "react";
import { KeyRound, Database, Network, Save, RefreshCw, CheckCircle } from "lucide-react";
import { API } from "@/lib/api";

interface CustomerSettingsProps {
  token: string;
}

interface CustomerSettingsData {
  openai_api_key: string;
  gemini_api_key: string;
  anthropic_api_key: string;
  groq_api_key: string;
  nvidia_nim_api_key: string;
  huggingface_api_key: string;
  tavily_api_key: string;
  qdrant_host: string;
  qdrant_port: string;
  qdrant_api_key: string;
  neo4j_uri: string;
  neo4j_user: string;
  neo4j_password: string;
}

const emptySettings: CustomerSettingsData = {
  openai_api_key: "",
  gemini_api_key: "",
  anthropic_api_key: "",
  groq_api_key: "",
  nvidia_nim_api_key: "",
  huggingface_api_key: "",
  tavily_api_key: "",
  qdrant_host: "",
  qdrant_port: "",
  qdrant_api_key: "",
  neo4j_uri: "",
  neo4j_user: "",
  neo4j_password: "",
};

export default function CustomerSettings({ token }: CustomerSettingsProps) {
  const [settings, setSettings] = useState<CustomerSettingsData>(emptySettings);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await fetch(API.customerSettings, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = (await res.json()) as CustomerSettingsData;
        setSettings({ ...emptySettings, ...data });
      } else {
        console.error("Failed to load customer settings:", res.statusText);
      }
    } catch (err) {
      console.error("Failed to load customer settings:", err);
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    const timer = window.setTimeout(() => void load(), 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  const update = (field: keyof CustomerSettingsData, value: string) => {
    setSettings((prev) => ({ ...prev, [field]: value }));
    setSaved(false);
  };

  const save = async () => {
    setSaving(true);
    try {
      const res = await fetch(API.customerSettings, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(settings),
      });
      setSaved(res.ok);
    } catch (err) {
      console.error("Failed to save customer settings:", err);
      setSaved(false);
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="h-full bg-[#131314] flex items-center justify-center">
        <RefreshCw className="w-6 h-6 text-blue-400 animate-spin" />
      </div>
    );
  }

  const input = (field: keyof CustomerSettingsData, label: string, type = "password") => (
    <label className="space-y-1.5">
      <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">{label}</span>
      <input
        type={type}
        value={settings[field]}
        onChange={(e) => update(field, e.target.value)}
        className="w-full bg-[#131314] border border-[#2d2f31] rounded-xl px-4 py-2.5 text-sm text-[#e3e3e3] outline-none focus:border-blue-500"
      />
    </label>
  );

  return (
    <div className="h-full bg-[#131314] overflow-y-auto px-4 md:px-0 py-8">
      <div className="max-w-3xl mx-auto space-y-8">
        <div>
          <h2 className="text-xl font-semibold text-slate-100 flex items-center gap-2">
            <KeyRound className="w-5 h-5 text-blue-400" />
            <span>Customer API Keys & Stores</span>
          </h2>
          <p className="text-xs text-slate-500 mt-1.5 font-medium">
            These values are saved in PostgreSQL for the logged-in customer and used for model calls, Tavily fallback, Qdrant RAG storage, and Neo4j graph settings.
          </p>
        </div>

        <section className="bg-[#1e1f20] border border-[#2d2f31]/40 rounded-2xl p-5 space-y-4">
          <h3 className="text-sm font-bold text-slate-200 flex items-center gap-2">
            <KeyRound className="w-4 h-4 text-blue-400" />
            AI Model & Search Keys
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {input("openai_api_key", "OpenAI API Key")}
            {input("huggingface_api_key", "Hugging Face API Key")}
            {input("gemini_api_key", "Gemini API Key")}
            {input("anthropic_api_key", "Anthropic API Key")}
            {input("groq_api_key", "Groq API Key")}
            {input("nvidia_nim_api_key", "NVIDIA NIM API Key")}
            {input("tavily_api_key", "Tavily API Key")}
          </div>
        </section>

        <section className="bg-[#1e1f20] border border-[#2d2f31]/40 rounded-2xl p-5 space-y-4">
          <h3 className="text-sm font-bold text-slate-200 flex items-center gap-2">
            <Database className="w-4 h-4 text-blue-400" />
            Qdrant Vector Store
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {input("qdrant_host", "Qdrant Host", "text")}
            {input("qdrant_port", "Qdrant Port", "text")}
            {input("qdrant_api_key", "Qdrant API Key")}
          </div>
        </section>

        <section className="bg-[#1e1f20] border border-[#2d2f31]/40 rounded-2xl p-5 space-y-4">
          <h3 className="text-sm font-bold text-slate-200 flex items-center gap-2">
            <Network className="w-4 h-4 text-blue-400" />
            Neo4j Graph Store
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {input("neo4j_uri", "Neo4j URI", "text")}
            {input("neo4j_user", "Neo4j User", "text")}
            {input("neo4j_password", "Neo4j Password")}
          </div>
        </section>

        <div className="flex items-center justify-end gap-3">
          {saved && (
            <span className="text-xs text-emerald-400 flex items-center gap-1">
              <CheckCircle className="w-4 h-4" />
              Saved
            </span>
          )}
          <button
            onClick={save}
            disabled={saving}
            className="bg-blue-600 hover:bg-blue-500 disabled:opacity-60 text-white rounded-xl px-5 py-2.5 flex items-center gap-2 text-sm font-bold"
          >
            {saving ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
            Save Customer Settings
          </button>
        </div>
      </div>
    </div>
  );
}
