"use client";

import React, { useState } from "react";
import { BookOpen, Upload, FileText, CheckCircle, AlertCircle, RefreshCw } from "lucide-react";
import { API } from "@/lib/api";

interface SlotSummary {
  id: string;
  slot_number: number;
}

interface UploadErrorResponse {
  detail?: string;
  message?: string;
}

interface KnowledgeManagerProps {
  token: string;
}

export default function KnowledgeManager({ token }: KnowledgeManagerProps) {
  const [file, setFile] = useState<File | null>(null);
  const [selectedSlot, setSelectedSlot] = useState("1");
  const [chunkSize, setChunkSize] = useState(1000);
  const [chunkOverlap, setChunkOverlap] = useState(200);
  const [loading, setLoading] = useState(false);
  const [statusMsg, setStatusMsg] = useState<{ type: "success" | "error"; text: string } | null>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
      setStatusMsg(null);
    }
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;

    setLoading(true);
    setStatusMsg(null);

    const formData = new FormData();
    formData.append("file", file);
    formData.append("slot_id", selectedSlot);
    formData.append("chunk_size", chunkSize.toString());
    formData.append("chunk_overlap", chunkOverlap.toString());

    try {
      // Find Slot UUID by slot number or just fallback to mock
      const slotsRes = await fetch(API.slots, {
        headers: { Authorization: `Bearer ${token}` },
      });
      let uuid = selectedSlot;
      if (slotsRes.ok) {
        const slots = (await slotsRes.json()) as SlotSummary[];
        const matching = slots.find((s) => s.slot_number === parseInt(selectedSlot));
        if (matching) uuid = matching.id;
      }

      formData.set("slot_id", uuid);

      const res = await fetch(API.knowledge.upload, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        body: formData,
      });

      if (res.ok) {
        const data = await res.json();
        setStatusMsg({
          type: "success",
          text: `Success: ${data.message || "File indexed successfully!"}`,
        });
        setFile(null);
      } else {
        const err = (await res.json()) as UploadErrorResponse;
        setStatusMsg({
          type: "error",
          text: `Upload failed: ${err.detail || err.message || "Unknown error"}`,
        });
      }
    } catch {
      setStatusMsg({
        type: "error",
        text: "Upload failed. Check backend, token, and Qdrant connection settings.",
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex-1 p-8 space-y-6 overflow-y-auto max-h-[calc(100vh-4rem)]">
      <div>
        <h2 className="text-2xl font-bold text-slate-100 flex items-center space-x-2">
          <BookOpen className="w-6 h-6 text-blue-500" />
          <span>Knowledge Ingestion Hub</span>
        </h2>
        <p className="text-slate-400 text-sm mt-1">
          Upload PDFs, Word docs, CSV tables, or JSON files to index them directly into Qdrant for active retriever search.
        </p>
      </div>

      <div className="max-w-2xl bg-slate-900/40 glass-panel rounded-2xl p-6 border border-slate-800">
        <form onSubmit={handleUpload} className="space-y-6">
          {/* File Upload Zone */}
          <div className="border-2 border-dashed border-slate-800 rounded-xl p-8 text-center bg-slate-950/20 hover:bg-slate-950/40 transition-all cursor-pointer relative group">
            <input
              type="file"
              onChange={handleFileChange}
              className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
              accept=".pdf,.docx,.xlsx,.pptx,.csv,.txt,.md,.json,.xml"
            />
            <div className="space-y-3">
              <div className="w-12 h-12 rounded-xl bg-blue-600/10 text-blue-500 flex items-center justify-center mx-auto group-hover:scale-110 transition-transform">
                <Upload className="w-6 h-6" />
              </div>
              <div>
                <p className="text-slate-200 font-semibold text-sm">
                  {file ? file.name : "Drag & drop files here, or browse"}
                </p>
                <p className="text-xs text-slate-500 mt-1">
                  Supports PDF, Docx, Excel, PPTX, CSV, MD, JSON (Max 100MB)
                </p>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {/* Target Slot Selector */}
            <div>
              <label className="text-xs font-semibold text-slate-400 block mb-1.5 uppercase tracking-wide">
                Target Pipeline Slot
              </label>
              <select
                value={selectedSlot}
                onChange={(e) => setSelectedSlot(e.target.value)}
                className="w-full bg-slate-950/60 border border-slate-800 rounded-xl px-3 py-2 text-sm text-slate-200 focus:border-blue-500 focus:outline-none transition-all"
              >
                <option value="1">Slot 1 (Vector DB)</option>
                <option value="2">Slot 2 (Vector DB)</option>
                <option value="3">Slot 3 (Vector DB)</option>
                <option value="4">Slot 4 (Vector DB)</option>
              </select>
            </div>

            {/* Chunk Size */}
            <div>
              <label className="text-xs font-semibold text-slate-400 block mb-1.5 uppercase tracking-wide">
                Chunk Size (words)
              </label>
              <input
                type="number"
                value={chunkSize}
                onChange={(e) => setChunkSize(parseInt(e.target.value) || 1000)}
                className="w-full bg-slate-950/60 border border-slate-800 rounded-xl px-3 py-2 text-sm text-slate-200 focus:border-blue-500 focus:outline-none transition-all"
              />
            </div>

            {/* Chunk Overlap */}
            <div>
              <label className="text-xs font-semibold text-slate-400 block mb-1.5 uppercase tracking-wide">
                Overlap (words)
              </label>
              <input
                type="number"
                value={chunkOverlap}
                onChange={(e) => setChunkOverlap(parseInt(e.target.value) || 200)}
                className="w-full bg-slate-950/60 border border-slate-800 rounded-xl px-3 py-2 text-sm text-slate-200 focus:border-blue-500 focus:outline-none transition-all"
              />
            </div>
          </div>

          {/* Status Message */}
          {statusMsg && (
            <div className={`p-4 rounded-xl flex items-start space-x-3 text-sm ${
              statusMsg.type === "success" 
                ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"
                : "bg-red-500/10 text-red-400 border border-red-500/20"
            }`}>
              {statusMsg.type === "success" ? (
                <CheckCircle className="w-5 h-5 flex-shrink-0" />
              ) : (
                <AlertCircle className="w-5 h-5 flex-shrink-0" />
              )}
              <span>{statusMsg.text}</span>
            </div>
          )}

          {/* Submit Button */}
          <button
            type="submit"
            disabled={!file || loading}
            className="w-full flex items-center justify-center space-x-2 bg-blue-600 hover:bg-blue-500 active:scale-95 text-white font-bold py-3 rounded-xl transition-all shadow-[0_4px_12px_rgba(37,99,235,0.2)] disabled:opacity-50 disabled:scale-100"
          >
            {loading ? (
              <>
                <RefreshCw className="w-5 h-5 animate-spin" />
                <span>Processing & Chunking Documents...</span>
              </>
            ) : (
              <>
                <FileText className="w-5 h-5" />
                <span>Index Document Into Slot Collection</span>
              </>
            )}
          </button>
        </form>
      </div>
    </div>
  );
}
