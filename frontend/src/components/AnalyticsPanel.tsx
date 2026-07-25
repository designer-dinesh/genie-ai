"use client";

import React, { useState } from "react";
import { BarChart3, TrendingUp, RefreshCw, Zap, Server } from "lucide-react";

export default function AnalyticsPanel() {
  const [refreshing, setRefreshing] = useState(false);

  const stats = [
    { label: "Active Models", value: "4", change: "Max Capacity" },
    { label: "Aggregate Latency", value: "624ms", change: "-84ms today" },
    { label: "Total Queries Run", value: "24,801", change: "+1,240 this hr" },
    { label: "Estimated Cost Savings", value: "$412.50", change: "Using local SLMs" },
  ];

  // SVG Chart Mock Datapoints
  const tokenFlowPoints = "10,90 40,75 70,82 100,50 130,40 160,55 190,30 220,15 250,25 280,5 310,12";
  const latencyPoints = "10,80 40,65 70,55 100,68 130,45 160,35 190,40 220,25 250,15 280,18 310,10";

  return (
    <div className="flex-1 p-8 space-y-6 overflow-y-auto max-h-[calc(100vh-4rem)]">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-100 flex items-center space-x-2">
            <BarChart3 className="w-6 h-6 text-blue-500" />
            <span>Operational Analytics</span>
          </h2>
          <p className="text-slate-400 text-sm mt-1">
            Real-time analytics, latency trends, cost calculations, and token usage breakdown.
          </p>
        </div>
        <button
          onClick={() => {
            setRefreshing(true);
            setTimeout(() => setRefreshing(false), 1000);
          }}
          className="flex items-center space-x-2 bg-slate-900 border border-slate-800 hover:border-slate-700 px-4 py-2 rounded-xl text-xs font-semibold text-slate-300 active:scale-95 transition-all"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? "animate-spin text-blue-400" : ""}`} />
          <span>Refresh Metrics</span>
        </button>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
        {stats.map((s, idx) => (
          <div key={idx} className="glass-panel p-5 rounded-2xl border border-slate-800/80 bg-slate-900/25">
            <span className="text-xs font-bold text-slate-500 uppercase tracking-wide">{s.label}</span>
            <h3 className="text-2xl font-extrabold text-slate-100 mt-2 tracking-tight">{s.value}</h3>
            <span className="text-xs text-blue-500 font-medium mt-1 block">{s.change}</span>
          </div>
        ))}
      </div>

      {/* Grid for Charts & Viz */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Token Flow SVG Line Chart */}
        <div className="xl:col-span-2 glass-panel p-6 rounded-2xl border border-slate-800/80 bg-slate-900/25 space-y-4">
          <div className="flex items-center justify-between">
            <h4 className="text-sm font-bold text-slate-300 flex items-center space-x-2">
              <TrendingUp className="w-4 h-4 text-blue-500" />
              <span>Token Flow Rate & Optimization Trends</span>
            </h4>
            <span className="text-xs font-semibold text-emerald-400 bg-emerald-500/10 border border-emerald-500/25 px-2.5 py-1 rounded-lg">
              94.2% Cache Hit Ratio
            </span>
          </div>

          <div className="relative h-64 w-full">
            <svg viewBox="0 0 320 100" className="w-full h-full overflow-visible">
              {/* Grid Lines */}
              <line x1="0" y1="20" x2="320" y2="20" stroke="rgba(255,255,255,0.03)" strokeWidth="1" />
              <line x1="0" y1="50" x2="320" y2="50" stroke="rgba(255,255,255,0.03)" strokeWidth="1" />
              <line x1="0" y1="80" x2="320" y2="80" stroke="rgba(255,255,255,0.03)" strokeWidth="1" />

              {/* Area Gradient */}
              <defs>
                <linearGradient id="chartGradientBlue" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#2563eb" stopOpacity="0.35" />
                  <stop offset="100%" stopColor="#2563eb" stopOpacity="0.0" />
                </linearGradient>
                <linearGradient id="chartGradientPurple" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#8b5cf6" stopOpacity="0.35" />
                  <stop offset="100%" stopColor="#8b5cf6" stopOpacity="0.0" />
                </linearGradient>
              </defs>

              {/* First Line (Tokens) */}
              <path
                d={`M 0 95 L ${tokenFlowPoints} L 320 95 Z`}
                fill="url(#chartGradientBlue)"
              />
              <polyline
                fill="none"
                stroke="#2563eb"
                strokeWidth="2.5"
                strokeLinecap="round"
                strokeLinejoin="round"
                points={tokenFlowPoints}
                className="drop-shadow-[0_2px_8px_rgba(37,99,235,0.4)]"
              />

              {/* Second Line (Latency) */}
              <path
                d={`M 0 95 L ${latencyPoints} L 320 95 Z`}
                fill="url(#chartGradientPurple)"
              />
              <polyline
                fill="none"
                stroke="#8b5cf6"
                strokeWidth="2"
                strokeDasharray="4 3"
                strokeLinecap="round"
                strokeLinejoin="round"
                points={latencyPoints}
              />
            </svg>
          </div>

          <div className="flex items-center justify-center space-x-6 text-xs text-slate-400 font-semibold">
            <div className="flex items-center space-x-2">
              <span className="w-3 h-3 rounded-full bg-blue-600"></span>
              <span>Tokens / Minute</span>
            </div>
            <div className="flex items-center space-x-2">
              <span className="w-3 h-3 rounded-full bg-purple-500 border border-dashed border-purple-600"></span>
              <span>Response Speed (ms)</span>
            </div>
          </div>
        </div>

        {/* Custom SVG Interactive Knowledge Graph */}
        <div className="glass-panel p-6 rounded-2xl border border-slate-800/80 bg-slate-900/25 space-y-4 flex flex-col justify-between">
          <div>
            <h4 className="text-sm font-bold text-slate-300 flex items-center space-x-2">
              <Zap className="w-4 h-4 text-purple-500" />
              <span>Real-time Knowledge Graph Viz</span>
            </h4>
            <p className="text-xs text-slate-500 mt-1">
              Active document connections extracted from RAG node queries.
            </p>
          </div>

          {/* Interactive Graph Box */}
          <div className="border border-slate-800/60 rounded-xl bg-slate-950/40 h-56 relative overflow-hidden flex items-center justify-center">
            <svg viewBox="0 0 100 100" className="w-44 h-44 overflow-visible">
              {/* Connection Lines */}
              <line x1="50" y1="50" x2="20" y2="30" stroke="#1e293b" strokeWidth="0.8" />
              <line x1="50" y1="50" x2="80" y2="30" stroke="#1e293b" strokeWidth="0.8" />
              <line x1="50" y1="50" x2="50" y2="85" stroke="#1e293b" strokeWidth="0.8" />
              <line x1="20" y1="30" x2="80" y2="30" stroke="#1e293b" strokeWidth="0.8" />

              {/* Central Query Node */}
              <circle cx="50" cy="50" r="7" fill="#2563eb" className="animate-pulse" />
              <text x="50" y="40" textAnchor="middle" fill="#94a3b8" fontSize="3" fontWeight="bold">QUERY CORE</text>

              {/* Connected Entity Nodes */}
              <circle cx="20" cy="30" r="5" fill="#10b981" />
              <text x="20" y="22" textAnchor="middle" fill="#64748b" fontSize="2.8">doc_summary.pdf</text>

              <circle cx="80" cy="30" r="5" fill="#8b5cf6" />
              <text x="80" y="22" textAnchor="middle" fill="#64748b" fontSize="2.8">users_table.sql</text>

              <circle cx="50" cy="85" r="5" fill="#f59e0b" />
              <text x="50" y="93" textAnchor="middle" fill="#64748b" fontSize="2.8">web_citation.html</text>
            </svg>
            <div className="absolute bottom-3 right-3 text-[10px] font-bold text-slate-600 bg-slate-950/80 px-2 py-0.5 rounded border border-slate-800">
              Live updates
            </div>
          </div>

          <div className="flex items-center justify-between text-xs text-slate-500 border-t border-slate-800/40 pt-3">
            <span className="flex items-center space-x-1">
              <Server className="w-3.5 h-3.5" />
              <span>Host Node: Neo4j community</span>
            </span>
            <span className="font-semibold text-slate-400">
              34 Entities Loaded
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
