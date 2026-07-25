"use client";

import React, { useEffect, useState } from "react";
import { Cpu, HardDrive, Sparkles } from "lucide-react";

export default function Header() {
  const [metrics, setMetrics] = useState({
    cpu: 24,
    mem: 58,
    status: "Healthy",
  });

  useEffect(() => {
    const timer = setInterval(() => {
      setMetrics({
        cpu: Math.floor(Math.random() * 15) + 15,
        mem: Math.floor(Math.random() * 5) + 55,
        status: "Healthy",
      });
    }, 4000);
    return () => clearInterval(timer);
  }, []);

  return (
    <header className="h-16 border-b border-slate-800 bg-slate-950/45 backdrop-blur-md flex items-center justify-between px-8 z-10 w-full">
      {/* Search / Context Status */}
      <div className="flex items-center space-x-2">
        <Sparkles className="w-5 h-5 text-blue-500" />
        <span className="text-sm font-semibold text-slate-300">Enterprise AI Orchestrator Core</span>
      </div>

      {/* Right side status indicators */}
      <div className="flex items-center space-x-6">
        {/* System CPU */}
        <div className="flex items-center space-x-2 text-xs">
          <Cpu className="w-4 h-4 text-slate-400" />
          <span className="text-slate-400 font-medium">CPU</span>
          <span className="text-slate-100 font-bold bg-slate-800/80 px-2 py-0.5 rounded-md border border-slate-700">
            {metrics.cpu}%
          </span>
        </div>

        {/* System Memory */}
        <div className="flex items-center space-x-2 text-xs">
          <HardDrive className="w-4 h-4 text-slate-400" />
          <span className="text-slate-400 font-medium">MEM</span>
          <span className="text-slate-100 font-bold bg-slate-800/80 px-2 py-0.5 rounded-md border border-slate-700">
            {metrics.mem}%
          </span>
        </div>

        {/* Health status badge */}
        <div className="flex items-center space-x-2">
          <span className="relative flex h-2.5 w-2.5">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500"></span>
          </span>
          <span className="text-xs font-bold text-emerald-400 uppercase tracking-wider">
            API Online
          </span>
        </div>
      </div>
    </header>
  );
}
