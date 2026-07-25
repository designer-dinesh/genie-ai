"use client";

import React from "react";
import { LayoutDashboard, MessageSquarePlus, Cpu, BookOpen, BarChart3 } from "lucide-react";

interface SidebarProps {
  currentView: string;
  setView: (view: string) => void;
}

export default function Sidebar({ currentView, setView }: SidebarProps) {
  const menuItems = [
    { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
    { id: "query", label: "Query Lab", icon: MessageSquarePlus },
    { id: "slots", label: "Slots Config", icon: Cpu },
    { id: "knowledge", label: "Knowledge Base", icon: BookOpen },
    { id: "analytics", label: "Analytics", icon: BarChart3 },
  ];

  return (
    <aside className="w-64 glass-panel border-r border-slate-800 flex flex-col h-screen sticky top-0">
      {/* Brand Header */}
      <div className="p-6 border-b border-slate-800 flex items-center space-x-3">
        <div className="w-9 h-9 rounded-xl bg-blue-600 flex items-center justify-center font-bold text-white shadow-[0_0_15px_rgba(37,99,235,0.4)]">
          Ω
        </div>
        <div>
          <h1 className="font-semibold text-slate-100 tracking-tight">OmniRAG OS</h1>
          <span className="text-xs text-blue-500 font-medium">Enterprise Control v1.0</span>
        </div>
      </div>

      {/* Navigation List */}
      <nav className="flex-1 px-4 py-6 space-y-1">
        {menuItems.map((item) => {
          const Icon = item.icon;
          const isActive = currentView === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setView(item.id)}
              className={`w-full flex items-center space-x-3 px-4 py-3 rounded-xl transition-all duration-200 text-left font-medium ${
                isActive
                  ? "bg-blue-600/15 text-blue-400 border border-blue-600/35 shadow-[inset_0_1px_1px_rgba(255,255,255,0.05)]"
                  : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/40 border border-transparent"
              }`}
            >
              <Icon className={`w-5 h-5 ${isActive ? "text-blue-400" : "text-slate-400"}`} />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>

      {/* User Session Info Footer */}
      <div className="p-4 border-t border-slate-800 bg-slate-950/40">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 rounded-full bg-gradient-to-tr from-blue-600 to-indigo-600 flex items-center justify-center font-bold text-white uppercase shadow-md">
            AD
          </div>
          <div>
            <h4 className="text-sm font-semibold text-slate-200">Admin User</h4>
            <p className="text-xs text-emerald-500 font-medium flex items-center">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 mr-1.5 animate-pulse"></span>
              Super Admin
            </p>
          </div>
        </div>
      </div>
    </aside>
  );
}
