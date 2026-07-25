"use client";

import React, { useState } from "react";
import { LogIn, UserPlus, RefreshCw } from "lucide-react";
import { API } from "@/lib/api";

interface AuthUser {
  id: string;
  email: string;
  username: string;
  full_name: string;
  role: string;
}

interface AuthPanelProps {
  onAuthenticated: (token: string, user: AuthUser) => void;
}

interface TokenResponse {
  access_token: string;
}

export default function AuthPanel({ onAuthenticated }: AuthPanelProps) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");

    try {
      if (mode === "register") {
        const registerRes = await fetch(API.auth.register, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            email,
            username,
            full_name: fullName,
            password,
            role: "admin",
          }),
        });
        if (!registerRes.ok) {
          let errMsg = "Registration failed. Check details or use another email.";
          try {
            const errData = await registerRes.json();
            if (errData && errData.detail) {
              if (Array.isArray(errData.detail)) {
                errMsg = errData.detail.map((d: any) => {
                  const field = d.loc && d.loc.length > 1 ? d.loc.slice(1).join(".") : "";
                  return field ? `${field}: ${d.msg}` : d.msg;
                }).join(", ");
              } else {
                errMsg = typeof errData.detail === "string" ? errData.detail : JSON.stringify(errData.detail);
              }
            } else if (errData && errData.message) {
              errMsg = errData.message;
            }
          } catch (e) {}
          throw new Error(errMsg);
        }
      }

      const loginRes = await fetch(API.auth.login, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      if (!loginRes.ok) {
        let errMsg = "Login failed. Check email and password.";
        try {
          const errData = await loginRes.json();
          if (errData && errData.message) {
            errMsg = errData.message;
          } else if (errData && errData.detail) {
            errMsg = typeof errData.detail === "string" ? errData.detail : JSON.stringify(errData.detail);
          }
        } catch (e) {}
        throw new Error(errMsg);
      }
      const tokenData = (await loginRes.json()) as TokenResponse;
      const meRes = await fetch(API.auth.me, {
        headers: { Authorization: `Bearer ${tokenData.access_token}` },
      });
      if (!meRes.ok) {
        throw new Error("Could not load user profile.");
      }
      const user = (await meRes.json()) as AuthUser;
      onAuthenticated(tokenData.access_token, user);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#131314] flex items-center justify-center p-6 text-[#e3e3e3]">
      <div className="w-full max-w-md bg-[#1e1f20] border border-[#2d2f31] rounded-2xl p-6 space-y-6">
        <div>
          <h1 className="text-xl font-semibold">OmniRAG Customer Access</h1>
          <p className="text-sm text-slate-400 mt-1">
            Login or register to use your own model keys, Tavily key, stores, and RAG data.
          </p>
        </div>

        <div className="grid grid-cols-2 gap-2 bg-[#131314] p-1 rounded-xl">
          {(["login", "register"] as const).map((item) => (
            <button
              key={item}
              onClick={() => setMode(item)}
              className={`py-2 rounded-lg text-sm font-semibold ${
                mode === item ? "bg-[#004a77]/30 text-[#c2e7ff]" : "text-slate-500"
              }`}
            >
              {item === "login" ? "Login" : "Register"}
            </button>
          ))}
        </div>

        <form onSubmit={submit} className="space-y-4">
          {mode === "register" && (
            <>
              <input
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="Username"
                className="w-full bg-[#131314] border border-[#2d2f31] rounded-xl px-4 py-3 text-sm outline-none focus:border-blue-500"
                required
              />
              <input
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Full name"
                className="w-full bg-[#131314] border border-[#2d2f31] rounded-xl px-4 py-3 text-sm outline-none focus:border-blue-500"
              />
            </>
          )}
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="Email"
            className="w-full bg-[#131314] border border-[#2d2f31] rounded-xl px-4 py-3 text-sm outline-none focus:border-blue-500"
            required
          />
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Password"
            className="w-full bg-[#131314] border border-[#2d2f31] rounded-xl px-4 py-3 text-sm outline-none focus:border-blue-500"
            required
          />

          {error && <p className="text-sm text-red-400">{error}</p>}

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-blue-600 hover:bg-blue-500 disabled:opacity-60 text-white rounded-xl py-3 flex items-center justify-center gap-2 font-bold"
          >
            {loading ? <RefreshCw className="w-4 h-4 animate-spin" /> : mode === "login" ? <LogIn className="w-4 h-4" /> : <UserPlus className="w-4 h-4" />}
            <span>{mode === "login" ? "Login" : "Create Account"}</span>
          </button>
        </form>
      </div>
    </div>
  );
}
