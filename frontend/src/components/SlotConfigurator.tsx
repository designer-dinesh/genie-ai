"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Save, RefreshCw, Check, Sliders } from "lucide-react";
import { API } from "@/lib/api";

interface Slot {
  id: string;
  slot_number: number;
  name: string;
  is_enabled: boolean;
  model_provider: string;
  model_name: string;
  rag_type: string;
  top_k: number;
  temperature: number;
  system_prompt: string;
}

interface SlotConfiguratorProps {
  token: string;
}

export default function SlotConfigurator({ token }: SlotConfiguratorProps) {
  const [slots, setSlots] = useState<Slot[]>([]);
  const [activeSlotIdx, setActiveSlotIdx] = useState(0);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  // Catalogs
  const providers = ["ollama", "huggingface", "openai", "gemini", "anthropic", "groq", "nvidia_nim"];
  const ragTypes = [
    "hybrid", "corrective", "adaptive", "self_rag", "multi_hop",
    "graph", "planning_agentic", "hierarchical", "sql", "multi_source", "web", "multimodal"
  ];

  const modelsCatalog: Record<string, string[]> = {
    ollama: ["qwen3:8b", "deepseek-r1:8b", "gemma3:4b", "mistral-small3:latest", "phi4:14b"],
    openai: ["gpt-4o", "gpt-4o-mini", "o1-mini"],
    gemini: ["gemini-2.0-flash", "gemini-1.5-pro"],
    anthropic: ["claude-3-5-sonnet-latest", "claude-3-5-haiku-latest"],
    groq: ["llama-3.3-70b-versatile", "mixtral-8x7b-32768"],
    huggingface: ["meta-llama/Llama-3.1-8B-Instruct", "mistralai/Mistral-7B-Instruct-v0.3", "Qwen/Qwen2.5-7B-Instruct"],
    nvidia_nim: ["nvidia/llama-3.1-nemotron-70b-instruct"]
  };

  const getMockSlots = useCallback((): Slot[] => [
    { id: "1", slot_number: 1, name: "Fast Local Pipeline", is_enabled: true, model_provider: "ollama", model_name: "qwen3:8b", rag_type: "hybrid", top_k: 5, temperature: 0.7, system_prompt: "" },
    { id: "2", slot_number: 2, name: "HF Reasoning Slot", is_enabled: true, model_provider: "huggingface", model_name: "meta-llama/Llama-3.1-8B-Instruct", rag_type: "self_rag", top_k: 5, temperature: 0.2, system_prompt: "" },
    { id: "3", slot_number: 3, name: "Cloud Analysis Slot", is_enabled: true, model_provider: "openai", model_name: "gpt-4o", rag_type: "corrective", top_k: 8, temperature: 0.5, system_prompt: "" },
    { id: "4", slot_number: 4, name: "Standby Planning Slot", is_enabled: false, model_provider: "gemini", model_name: "gemini-2.0-flash", rag_type: "planning_agentic", top_k: 6, temperature: 0.8, system_prompt: "" },
  ], []);

  const fetchSlots = useCallback(async () => {
    try {
      setLoading(true);
      const res = await fetch(API.slots, {
        headers: { "Authorization": `Bearer ${token}` }
      });
      if (res.ok) {
        const data = (await res.json()) as Slot[];
        setSlots(data);
      } else {
        setSlots(getMockSlots());
      }
    } catch {
      setSlots(getMockSlots());
    } finally {
      setLoading(false);
    }
  }, [getMockSlots, token]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void fetchSlots();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [fetchSlots]);

  const handleUpdateField = (field: keyof Slot, value: Slot[keyof Slot]) => {
    setSlots(slots.map((s, idx) => {
      if (idx === activeSlotIdx) {
        const updated = { ...s, [field]: value };
        if (field === "model_provider" && typeof value === "string") {
          updated.model_name = modelsCatalog[value]?.[0] || "";
        }
        return updated;
      }
      return s;
    }));
  };

  const saveActiveSlot = async () => {
    const slot = slots[activeSlotIdx];
    setSaving(true);
    try {
      const res = await fetch(`${API.slots}/${slot.id}`, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${token}`
        },
        body: JSON.stringify(slot)
      });
      if (res.ok) {
        const updated = await res.json();
        setSlots(slots.map(s => s.id === slot.id ? updated : s));
      }
    } catch (err) {
      console.error("Save slot failed", err);
    } finally {
      setTimeout(() => setSaving(false), 600);
    }
  };

  if (loading) {
    return (
      <div className="h-full flex items-center justify-center bg-[#131314]">
        <RefreshCw className="w-6 h-6 text-blue-400 animate-spin" />
      </div>
    );
  }

  const activeSlot = slots[activeSlotIdx];

  return (
    <div className="h-full bg-[#131314] overflow-y-auto px-4 md:px-0 py-8">
      <div className="max-w-2xl mx-auto space-y-8">
        {/* Header */}
        <div>
          <h2 className="text-xl font-semibold text-slate-100 flex items-center space-x-2">
            <Sliders className="w-5 h-5 text-blue-400" />
            <span>Settings</span>
          </h2>
          <p className="text-xs text-slate-500 mt-1.5 font-medium">
            Configure backend parallel slots, RAG pipelines, and model adapters.
          </p>
        </div>

        {/* Slot selection pills */}
        <div className="flex border-b border-[#2d2f31]/40 pb-px">
          {slots.map((s, idx) => (
            <button
              key={s.id}
              onClick={() => setActiveSlotIdx(idx)}
              className={`px-5 py-3 text-sm font-semibold transition-all relative cursor-pointer ${
                activeSlotIdx === idx 
                  ? "text-blue-400" 
                  : "text-slate-500 hover:text-slate-300"
              }`}
            >
              <span>Slot {s.slot_number}</span>
              {activeSlotIdx === idx && (
                <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-blue-500 rounded-full" />
              )}
            </button>
          ))}
        </div>

        {/* Configurations Card */}
        {activeSlot && (
          <div className="space-y-6">
            {/* Status toggle */}
            <div className="flex items-center justify-between bg-[#1e1f20] border border-[#2d2f31]/40 rounded-2xl p-4">
              <div>
                <span className="text-sm font-semibold text-slate-200 block">Enable Slot</span>
                <span className="text-[11px] text-slate-500 font-semibold">Active slots run in parallel during queries</span>
              </div>
              <button
                onClick={() => handleUpdateField("is_enabled", !activeSlot.is_enabled)}
                className={`px-4 py-1.5 rounded-full text-xs font-bold border transition-all ${
                  activeSlot.is_enabled
                    ? "bg-[#004a77]/20 text-[#c2e7ff] border-[#004a77]"
                    : "bg-transparent text-slate-500 border-[#2d2f31]"
                }`}
              >
                {activeSlot.is_enabled ? "Active" : "Disabled"}
              </button>
            </div>

            {/* Config Fields grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              {/* Provider */}
              <div className="space-y-2">
                <label className="text-xs font-semibold text-slate-400 block uppercase tracking-wider">Model Provider</label>
                <select
                  value={activeSlot.model_provider}
                  onChange={(e) => handleUpdateField("model_provider", e.target.value)}
                  className="w-full bg-[#1e1f20] border border-[#2d2f31] rounded-xl px-4 py-2.5 text-sm text-[#e3e3e3] focus:border-blue-500 focus:outline-none transition-all"
                >
                  {providers.map(p => (
                    <option key={p} value={p}>{p}</option>
                  ))}
                </select>
              </div>

              {/* Model Name */}
              <div className="space-y-2">
                <label className="text-xs font-semibold text-slate-400 block uppercase tracking-wider">Model Name</label>
                <select
                  value={activeSlot.model_name}
                  onChange={(e) => handleUpdateField("model_name", e.target.value)}
                  className="w-full bg-[#1e1f20] border border-[#2d2f31] rounded-xl px-4 py-2.5 text-sm text-[#e3e3e3] focus:border-blue-500 focus:outline-none transition-all"
                >
                  {(modelsCatalog[activeSlot.model_provider] || []).map(m => (
                    <option key={m} value={m}>{m}</option>
                  ))}
                </select>
              </div>

              {/* RAG type */}
              <div className="space-y-2">
                <label className="text-xs font-semibold text-slate-400 block uppercase tracking-wider">RAG Strategy</label>
                <select
                  value={activeSlot.rag_type}
                  onChange={(e) => handleUpdateField("rag_type", e.target.value)}
                  className="w-full bg-[#1e1f20] border border-[#2d2f31] rounded-xl px-4 py-2.5 text-sm text-[#e3e3e3] focus:border-blue-500 focus:outline-none transition-all"
                >
                  {ragTypes.map(r => (
                    <option key={r} value={r}>{r}</option>
                  ))}
                </select>
              </div>

              {/* Retrieval size */}
              <div className="space-y-2">
                <label className="text-xs font-semibold text-slate-400 block uppercase tracking-wider">Retrieval Top-K</label>
                <input
                  type="number"
                  min="1"
                  max="20"
                  value={activeSlot.top_k}
                  onChange={(e) => handleUpdateField("top_k", parseInt(e.target.value) || 5)}
                  className="w-full bg-[#1e1f20] border border-[#2d2f31] rounded-xl px-4 py-2.5 text-sm text-[#e3e3e3] focus:border-blue-500 focus:outline-none transition-all"
                />
              </div>
            </div>

            {/* Custom persona instructions */}
            <div className="space-y-2">
              <label className="text-xs font-semibold text-slate-400 block uppercase tracking-wider">System Prompt Persona</label>
              <textarea
                value={activeSlot.system_prompt || ""}
                onChange={(e) => handleUpdateField("system_prompt", e.target.value)}
                placeholder="Tony Stark mode, concise bullet points only, formal academic tone, etc."
                className="w-full h-24 bg-[#1e1f20] border border-[#2d2f31] rounded-xl px-4 py-3 text-sm text-[#e3e3e3] focus:border-blue-500 focus:outline-none transition-all resize-none placeholder-[#80868b]"
              />
            </div>

            {/* Save trigger */}
            <div className="flex items-center justify-between border-t border-[#2d2f31]/40 pt-4">
              <span className="text-[11px] text-slate-500 font-semibold">Changes applied instantly on save</span>
              <button
                onClick={saveActiveSlot}
                disabled={saving}
                className="flex items-center space-x-2 bg-[#004a77]/20 border border-[#2d2f31] hover:bg-[#004a77]/35 text-[#c2e7ff] text-xs font-bold px-5 py-2.5 rounded-xl transition-all disabled:opacity-50"
              >
                {saving ? (
                  <>
                    <Check className="w-3.5 h-3.5" />
                    <span>Saved</span>
                  </>
                ) : (
                  <>
                    <Save className="w-3.5 h-3.5" />
                    <span>Save Configuration</span>
                  </>
                )}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
