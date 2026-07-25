"use client";

import React, { useState } from "react";
import { 
  Menu, 
  MessageSquare, 
  Settings as SettingsIcon, 
  Plus, 
  Sliders,
  BookOpen,
  KeyRound,
  LogOut,
} from "lucide-react";
import AuthPanel from "@/components/AuthPanel";
import CustomerSettings from "@/components/CustomerSettings";
import KnowledgeManager from "@/components/KnowledgeManager";
import QueryInterface from "@/components/QueryInterface";
import SlotConfigurator from "@/components/SlotConfigurator";

interface AuthUser {
  id: string;
  email: string;
  username: string;
  full_name: string;
  role: string;
}

export default function Home() {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [activeTab, setActiveTab] = useState<"chat" | "settings" | "knowledge" | "account">("chat");
  const [token, setToken] = useState(() => {
    if (typeof window === "undefined") return "";
    return window.localStorage.getItem("omnirag_token") || "";
  });
  const [user, setUser] = useState<AuthUser | null>(() => {
    if (typeof window === "undefined") return null;
    const storedUser = window.localStorage.getItem("omnirag_user");
    return storedUser ? (JSON.parse(storedUser) as AuthUser) : null;
  });
  const chatSessions = [
    "Evaluate system performance",
    "Compare hybrid vs corrective RAG",
    "Configure local deepseek model"
  ];
  const [currentSessionIndex, setCurrentSessionIndex] = useState<number>(-1);

  const handleAuthenticated = (nextToken: string, nextUser: AuthUser) => {
    window.localStorage.setItem("omnirag_token", nextToken);
    window.localStorage.setItem("omnirag_user", JSON.stringify(nextUser));
    setToken(nextToken);
    setUser(nextUser);
  };

  const logout = () => {
    window.localStorage.removeItem("omnirag_token");
    window.localStorage.removeItem("omnirag_user");
    setToken("");
    setUser(null);
  };

  if (!token) {
    return <AuthPanel onAuthenticated={handleAuthenticated} />;
  }

  return (
    <div className="flex h-screen w-screen bg-[#131314] text-[#e3e3e3] font-sans overflow-hidden">
      {/* Gemini-Style Sidebar */}
      <aside 
        className={`bg-[#1e1f20] flex flex-col h-full transition-all duration-350 z-20 ${
          sidebarOpen ? "w-68" : "w-16"
        } border-r border-[#2d2f31]/40`}
      >
        {/* Top: Menu toggle & New Chat */}
        <div className="p-3.5 space-y-4">
          <button 
            onClick={() => setSidebarOpen(!sidebarOpen)}
            className="p-2.5 hover:bg-[#2d2f31] rounded-full transition-colors duration-200 text-slate-400 hover:text-slate-200"
          >
            <Menu className="w-5 h-5" />
          </button>

          <button
            onClick={() => {
              setActiveTab("chat");
              setCurrentSessionIndex(-1);
            }}
            className={`flex items-center rounded-full transition-all duration-200 ${
              sidebarOpen 
                ? "px-4 py-3 bg-[#1a1a1c] border border-[#2d2f31] hover:bg-[#282a2c] w-full space-x-3 text-sm font-semibold" 
                : "p-3 bg-[#1a1a1c] border border-[#2d2f31] hover:bg-[#282a2c] mx-auto"
            }`}
          >
            <Plus className="w-5 h-5 text-blue-400" />
            {sidebarOpen && <span className="text-slate-300">New chat</span>}
          </button>
        </div>

        {/* Middle: Recent Chats */}
        <div className="flex-grow overflow-y-auto px-3.5 py-2 space-y-1">
          {sidebarOpen && (
            <div className="px-3 py-2 text-xs font-bold text-slate-500 uppercase tracking-wider">
              Recent
            </div>
          )}
          {chatSessions.map((session, idx) => (
            <button
              key={idx}
              onClick={() => {
                setActiveTab("chat");
                setCurrentSessionIndex(idx);
              }}
              className={`w-full flex items-center rounded-full px-3 py-2.5 transition-all duration-200 text-left text-sm ${
                currentSessionIndex === idx && activeTab === "chat"
                  ? "bg-[#004a77]/20 text-[#c2e7ff] font-medium"
                  : "text-slate-400 hover:text-slate-200 hover:bg-[#2d2f31]/60"
              }`}
            >
              <MessageSquare className="w-4 h-4 mr-3 flex-shrink-0" />
              {sidebarOpen && <span className="truncate pr-2">{session}</span>}
            </button>
          ))}
        </div>

        {/* Bottom: Settings & Help */}
        <div className="p-3.5 border-t border-[#2d2f31]/40 space-y-1">
          <button
            onClick={() => setActiveTab("settings")}
            className={`w-full flex items-center rounded-full px-3 py-2.5 transition-all duration-200 text-left text-sm ${
              activeTab === "settings"
                ? "bg-[#004a77]/20 text-[#c2e7ff] font-medium"
                : "text-slate-400 hover:text-slate-200 hover:bg-[#2d2f31]/60"
            }`}
          >
            <SettingsIcon className="w-4 h-4 mr-3" />
            {sidebarOpen && <span>Settings</span>}
          </button>
          <button
            onClick={() => setActiveTab("knowledge")}
            className={`w-full flex items-center rounded-full px-3 py-2.5 transition-all duration-200 text-left text-sm ${
              activeTab === "knowledge"
                ? "bg-[#004a77]/20 text-[#c2e7ff] font-medium"
                : "text-slate-400 hover:text-slate-200 hover:bg-[#2d2f31]/60"
            }`}
          >
            <BookOpen className="w-4 h-4 mr-3" />
            {sidebarOpen && <span>My RAG Data</span>}
          </button>
          <button
            onClick={() => setActiveTab("account")}
            className={`w-full flex items-center rounded-full px-3 py-2.5 transition-all duration-200 text-left text-sm ${
              activeTab === "account"
                ? "bg-[#004a77]/20 text-[#c2e7ff] font-medium"
                : "text-slate-400 hover:text-slate-200 hover:bg-[#2d2f31]/60"
            }`}
          >
            <KeyRound className="w-4 h-4 mr-3" />
            {sidebarOpen && <span>API Keys</span>}
          </button>
          <div className={`flex items-center px-3 py-2.5 text-xs text-slate-500 font-semibold ${sidebarOpen ? "justify-between" : "justify-center"}`}>
            {sidebarOpen && <span>{user?.username || "Customer"}</span>}
            <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col overflow-hidden relative">
        {/* Header with Slot overview dropdown */}
        <header className="h-14 border-b border-[#2d2f31]/30 flex items-center justify-between px-6 bg-[#131314] z-10">
          <div className="flex items-center space-x-2">
            <span className="text-base font-semibold text-[#e3e3e3] tracking-tight">OmniRAG</span>
            <span className="text-xs bg-[#2d2f31] text-[#9bb2e1] px-2 py-0.5 rounded-full font-bold">Slot Control</span>
          </div>
          <div className="flex items-center space-x-4">
            <span className="text-xs text-slate-500 hidden sm:block">
              {user?.email}
            </span>
            <button 
              onClick={() => setActiveTab("settings")}
              className="flex items-center space-x-1.5 px-3 py-1.5 rounded-xl border border-[#2d2f31] bg-[#1e1f20] hover:bg-[#2d2f31] transition-all text-xs font-semibold text-slate-300"
            >
              <Sliders className="w-3.5 h-3.5" />
              <span>Configure Slots</span>
            </button>
            <button
              onClick={logout}
              className="w-8 h-8 rounded-xl border border-[#2d2f31] bg-[#1e1f20] hover:bg-[#2d2f31] text-slate-400 flex items-center justify-center"
              title="Logout"
            >
              <LogOut className="w-3.5 h-3.5" />
            </button>
          </div>
        </header>

        {/* Active Panel View */}
        <div className="flex-1 overflow-hidden">
          {activeTab === "settings" ? (
            <SlotConfigurator token={token} />
          ) : activeTab === "knowledge" ? (
            <KnowledgeManager token={token} />
          ) : activeTab === "account" ? (
            <CustomerSettings token={token} />
          ) : (
            <QueryInterface
              token={token}
              initialPrompt={currentSessionIndex >= 0 ? chatSessions[currentSessionIndex] : ""}
            />
          )}
        </div>
      </main>
    </div>
  );
}
