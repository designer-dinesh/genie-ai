"use client";

import React, { useState, useEffect, useRef } from "react";
import { 
  Send, 
  RefreshCw, 
  ShieldCheck, 
  FileText, 
  Info
} from "lucide-react";
import { API } from "@/lib/api";

interface SlotResponse {
  slot_number: number;
  model_name: string;
  rag_type: string;
  answer: string;
  confidence: number;
  latency_ms: number;
  evidence_count: number;
}

interface QueryMetrics {
  confidence_score: number;
  web_search_triggered: boolean;
  total_tokens: number;
  processing_time_ms: number;
  document_references: string[];
  web_references: string[];
  slot_results: SlotResponse[];
  reasoning_summary: string;
  risk_analysis: string;
}

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  metrics?: QueryMetrics;
}

interface QueryResponse {
  final_answer: string;
  confidence_score: number;
  web_search_triggered: boolean;
  total_tokens: number;
  processing_time_ms: number;
  document_references: string[];
  web_references: string[];
  slot_results: SlotResponse[];
  reasoning_summary: string;
  risk_analysis: string;
}

interface QueryInterfaceProps {
  initialPrompt?: string;
  token: string;
}

export default function QueryInterface({ initialPrompt = "", token }: QueryInterfaceProps) {
  const [query, setQuery] = useState(initialPrompt);
  const [loading, setLoading] = useState(false);
  
  // Chat History
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  
  // Panel state to show pipeline trace details
  const [activeMetrics, setActiveMetrics] = useState<QueryMetrics | null>(null);
  const [showTraceModal, setShowTraceModal] = useState(false);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Suggestions list like Gemini
  const suggestions = [
    { text: "Compare hybrid vs corrective RAG strategy", sub: "Performance analysis" },
    { text: "Which slots are running local models?", sub: "Pipeline inspection" },
    { text: "Submit test query to verify web search fallback", sub: "Failover check" }
  ];

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim() || loading) return;

    const userMsg = query;
    setMessages(prev => [...prev, { role: "user", content: userMsg }]);
    setQuery("");
    setLoading(true);

    try {
      const response = await fetch(API.query, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          query: userMsg,
        }),
      });

      if (!response.ok) {
        let errorText = "API request failed with status " + response.status;
        try {
          const errJson = await response.json();
          if (errJson.detail) {
            errorText = typeof errJson.detail === "string" ? errJson.detail : JSON.stringify(errJson.detail);
          } else if (errJson.message) {
            errorText = errJson.message;
          }
        } catch (_) {}
        throw new Error(errorText);
      }
      const data = (await response.json()) as QueryResponse;

      setMessages(prev => [...prev, { 
        role: "assistant", 
        content: data.final_answer,
        metrics: {
          confidence_score: data.confidence_score,
          web_search_triggered: data.web_search_triggered,
          total_tokens: data.total_tokens,
          processing_time_ms: data.processing_time_ms,
          document_references: data.document_references,
          web_references: data.web_references,
          slot_results: data.slot_results,
          reasoning_summary: data.reasoning_summary,
          risk_analysis: data.risk_analysis
        }
      }]);

    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : "Connection error occurred.";
      setMessages(prev => [...prev, { 
        role: "assistant", 
        content: `⚠️ Query processing error: ${errorMessage}\n\nPlease check your slot configurations, backend status, or API key settings.`,
      }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="h-full flex flex-col justify-between bg-[#131314] relative">
      {/* Messages Stream */}
      <div className="flex-1 overflow-y-auto px-4 md:px-0 py-6">
        <div className="max-w-3xl mx-auto space-y-8">
          {messages.length === 0 ? (
            /* Welcome / Starter View (Gemini Style) */
            <div className="py-12 md:py-20 space-y-12">
              <div className="space-y-3">
                <h1 className="text-4xl md:text-5xl font-semibold tracking-tight">
                  <span className="bg-gradient-to-r from-[#4285f4] via-[#9b72cb] to-[#d96570] bg-clip-text text-transparent">
                    Hello, Admin
                  </span>
                </h1>
                <p className="text-2xl md:text-3xl font-medium text-[#444746] tracking-tight">
                  How can I help you configure or query the platform today?
                </p>
              </div>

              {/* Suggestions Grid */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {suggestions.map((s, idx) => (
                  <button
                    key={idx}
                    onClick={() => setQuery(s.text)}
                    className="p-5 rounded-2xl bg-[#1e1f20] border border-[#2d2f31]/50 hover:bg-[#2d2f31]/50 text-left transition-all duration-200 cursor-pointer group"
                  >
                    <p className="text-sm font-semibold text-slate-200 line-clamp-2 leading-snug group-hover:text-white">
                      {s.text}
                    </p>
                    <span className="text-[11px] font-bold text-slate-500 block mt-3 uppercase tracking-wide">
                      {s.sub}
                    </span>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            /* Dialogue Bubbles */
            <div className="space-y-8 pt-4">
              {messages.map((m, idx) => (
                <div key={idx} className="space-y-4">
                  {/* User Bubble */}
                  {m.role === "user" ? (
                    <div className="flex justify-end">
                      <div className="bg-[#2d2f31] text-slate-100 px-5 py-3 rounded-2xl max-w-[85%] text-[14px] leading-relaxed shadow-sm">
                        {m.content}
                      </div>
                    </div>
                  ) : (
                    /* Assistant Bubble */
                    <div className="flex items-start space-x-4">
                      {/* Brand Icon */}
                      <div className="w-8 h-8 rounded-full bg-[#1e1f20] border border-[#2d2f31] flex items-center justify-center text-blue-400 font-semibold shadow-sm text-sm">
                        Ω
                      </div>
                      <div className="flex-1 space-y-4 max-w-[90%]">
                        <div className="text-[14.5px] text-[#e3e3e3] leading-relaxed whitespace-pre-wrap">
                          {m.content}
                        </div>

                        {/* Interactive metadata / trace details trigger */}
                        {m.metrics && (
                          <div className="flex items-center space-x-3 pt-2">
                            <button
                              onClick={() => {
                                setActiveMetrics(m.metrics ?? null);
                                setShowTraceModal(true);
                              }}
                              className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg border border-[#2d2f31] bg-[#1e1f20] hover:bg-[#2d2f31] transition-all text-xs font-semibold text-blue-400"
                            >
                              <Info className="w-3.5 h-3.5" />
                              <span>Show Decision Intelligence</span>
                            </button>
                            <span className="text-[11px] text-slate-500 font-medium">
                              Speed: {m.metrics.processing_time_ms}ms · Confidence: {(m.metrics.confidence_score * 100).toFixed(0)}%
                            </span>
                          </div>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}

          {/* Loader bubble */}
          {loading && (
            <div className="flex items-start space-x-4">
              <div className="w-8 h-8 rounded-full bg-[#1e1f20] border border-[#2d2f31] flex items-center justify-center text-blue-400 font-semibold text-sm">
                Ω
              </div>
              <div className="flex items-center space-x-2.5 px-5 py-3 bg-[#1e1f20]/50 border border-[#2d2f31]/40 rounded-2xl max-w-sm">
                <RefreshCw className="w-4 h-4 text-blue-400 animate-spin" />
                <span className="text-xs text-slate-400 font-semibold">
                  Synthesizing parallel RAG sources...
                </span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Input Console Box */}
      <div className="p-4 border-t border-[#2d2f31]/30 bg-[#131314]">
        <div className="max-w-3xl mx-auto">
          <form onSubmit={handleSubmit} className="relative">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Ask OmniRAG OS..."
              disabled={loading}
              className="w-full bg-[#1e1f20] border border-transparent focus:border-[#2d2f31] rounded-3xl py-4.5 pl-6 pr-14 text-sm text-[#e3e3e3] placeholder-[#80868b] focus:outline-none focus:bg-[#242526] transition-all shadow-md"
            />
            <button
              type="submit"
              disabled={!query.trim() || loading}
              className="absolute right-3 top-1/2 -translate-y-1/2 w-10 h-10 rounded-full bg-[#004a77]/20 border border-[#2d2f31] hover:bg-[#004a77]/35 text-[#c2e7ff] flex items-center justify-center transition-all disabled:opacity-30 disabled:hover:bg-[#1e1f20] disabled:text-[#80868b]"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
          <div className="text-[11px] text-slate-500 text-center mt-2.5 font-semibold">
            Dynamic RAG platform can switched slots parameters on the fly via Settings
          </div>
        </div>
      </div>

      {/* Slide-out / Modal details panel for Decision Trace */}
      {showTraceModal && activeMetrics && (
        <div className="absolute inset-0 bg-black/60 backdrop-blur-sm z-30 flex items-center justify-center p-4">
          <div className="bg-[#1e1f20] border border-[#2d2f31] rounded-3xl max-w-2xl w-full max-h-[85vh] overflow-y-auto p-6 space-y-6 shadow-2xl">
            <div className="flex items-center justify-between border-b border-[#2d2f31] pb-4">
              <h3 className="font-bold text-slate-100 text-base flex items-center space-x-2">
                <ShieldCheck className="w-5 h-5 text-blue-400" />
                <span>Decision Intelligence Trace</span>
              </h3>
              <button 
                onClick={() => setShowTraceModal(false)}
                className="text-slate-400 hover:text-slate-200 text-xs font-bold bg-[#2d2f31] px-3 py-1.5 rounded-lg border border-transparent hover:border-slate-600 transition-all"
              >
                Close
              </button>
            </div>

            {/* Confidence metric */}
            <div className="bg-[#131314] rounded-2xl p-4 border border-[#2d2f31]/40 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Confidence Score</span>
                <span className="text-[#c2e7ff] font-extrabold text-sm">{(activeMetrics.confidence_score * 100).toFixed(0)}%</span>
              </div>
              <div className="bg-[#2d2f31] h-1.5 rounded-full overflow-hidden">
                <div 
                  className="bg-blue-500 h-full rounded-full transition-all duration-300"
                  style={{ width: `${activeMetrics.confidence_score * 100}%` }}
                ></div>
              </div>
            </div>

            {/* Trace Details per slot */}
            <div className="space-y-3">
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider block">Parallel Slot Verification</span>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                {activeMetrics.slot_results?.map((res, idx) => (
                  <div key={idx} className="bg-[#131314] rounded-xl p-3 border border-[#2d2f31]/30 text-xs space-y-2">
                    <div className="flex items-center justify-between font-bold">
                      <span className="text-slate-300">Slot {res.slot_number}</span>
                      <span className="text-emerald-500">{(res.confidence * 100).toFixed(0)}%</span>
                    </div>
                    <div className="space-y-1 text-slate-500 text-[11px]">
                      <div>Model: <span className="text-slate-300 font-semibold">{res.model_name}</span></div>
                      <div>RAG: <span className="text-slate-300 font-semibold">{res.rag_type}</span></div>
                      <div>Speed: <span className="text-slate-300 font-semibold">{res.latency_ms}ms</span></div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* References */}
            {activeMetrics.document_references?.length > 0 && (
              <div className="space-y-2">
                <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider block">Evidence Sources</span>
                <div className="space-y-1.5">
                  {activeMetrics.document_references.map((ref: string, i: number) => (
                    <div key={i} className="flex items-center space-x-2 text-xs text-slate-300 bg-[#131314] p-2 rounded-lg border border-[#2d2f31]/30">
                      <FileText className="w-3.5 h-3.5 text-blue-400" />
                      <span className="truncate">{ref}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Consensus reasoning */}
            {activeMetrics.reasoning_summary && (
              <div className="bg-[#131314] p-4 rounded-xl border border-[#2d2f31]/30 text-xs space-y-1.5">
                <span className="font-bold text-slate-300 block">Consensus Summary</span>
                <p className="text-slate-400 leading-normal">{activeMetrics.reasoning_summary}</p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
