"use client";

import React, { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { toast } from "sonner";
import { Bot, Send, ExternalLink, Paperclip } from "lucide-react";
import { API_BASE, apiFetch } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import type { BillSummary } from "@/lib/types";
import { Badge, Button, Card, Input, Select } from "@/components/ui/primitives";

interface ChatMsg {
  role: "user" | "assistant";
  content: string;
  provider_used?: string;
  citations?: Array<{ title: string; notification_number?: string; official_url?: string }>;
}

const SUGGESTIONS = [
  "Is a restaurant service charge mandatory in India?",
  "Calculate 18% GST on ₹2,500",
  "What changed in hotel GST under GST 2.0 in September 2025?",
  "Are hospital ICU charges exempt from GST?",
  "How can I verify a merchant's GSTIN?",
];

function AssistantInner() {
  const params = useSearchParams();
  const { lang } = useI18n();
  const [billId, setBillId] = useState(params.get("bill_id") || "");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [allowAi, setAllowAi] = useState(false);
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<ChatMsg[]>([]);
  const [streaming, setStreaming] = useState(false);

  const { data: bills = [] } = useQuery<BillSummary[]>({
    queryKey: ["bills", "assistant"],
    queryFn: () => apiFetch("/bills?limit=50"),
  });

  const sendMessage = async (promptText: string) => {
    const trimmed = promptText.trim();
    if (!trimmed || streaming) return;
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: trimmed }, { role: "assistant", content: "" }]);
    setStreaming(true);

    try {
      const res = await fetch(`${API_BASE}/assistant/chat/stream`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: trimmed,
          conversation_id: conversationId,
          bill_id: billId || null,
          language: lang,
          allow_external_ai: allowAi,
        }),
      });
      if (!res.ok || !res.body) {
        const errText = await res.text();
        throw new Error(errText || `Request failed (${res.status})`);
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buf = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        const events = buf.split("\n\n");
        buf = events.pop() || "";
        for (const chunk of events) {
          const line = chunk.trim();
          if (!line.startsWith("data:")) continue;
          const payload = JSON.parse(line.slice(5).trim());
          if (payload.type === "meta") {
            setConversationId(payload.conversation_id);
            setMessages((prev) => {
              const copy = [...prev];
              copy[copy.length - 1] = {
                ...copy[copy.length - 1],
                provider_used: payload.provider_used,
                citations: payload.citations || [],
              };
              return copy;
            });
          } else if (payload.type === "delta") {
            setMessages((prev) => {
              const copy = [...prev];
              copy[copy.length - 1] = {
                ...copy[copy.length - 1],
                content: copy[copy.length - 1].content + payload.text,
              };
              return copy;
            });
          }
        }
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Assistant error.");
      setMessages((prev) => prev.slice(0, -1));
    } finally {
      setStreaming(false);
    }
  };

  return (
    <div className="space-y-4 max-w-5xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">AI Tax &amp; Consumer Rights Assistant</h1>
          <p className="text-sm text-[var(--foreground-muted)]">
            Grounded in official regulations, deterministic calculations, and your attached bill context ({lang === "hi" ? "Hindi" : "English"}).
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center gap-1.5">
            <Paperclip className="h-3.5 w-3.5 text-[var(--foreground-muted)]" />
            <Select value={billId} onChange={(e) => setBillId(e.target.value)} className="h-9 text-xs w-48">
              <option value="">No bill attached</option>
              {bills.map((b) => <option key={b.id} value={b.id}>{b.merchant_name || b.title}</option>)}
            </Select>
          </div>
          <label className="text-xs flex items-center gap-1.5 cursor-pointer text-[var(--foreground-muted)]">
            <input type="checkbox" checked={allowAi} onChange={(e) => setAllowAi(e.target.checked)} />
            Use External AI (if configured)
          </label>
        </div>
      </div>

      <Card className="flex flex-col h-[600px] overflow-hidden">
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center space-y-5">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-400">
                <Bot className="h-6 w-6" />
              </div>
              <div>
                <p className="text-sm font-semibold">Ask about taxes, extra charges, or consumer rights</p>
                <p className="text-xs text-[var(--foreground-muted)] mt-1">
                  If no external AI key is configured, answers use deterministic rules, GST calculations, and cited official notifications.
                </p>
              </div>
              <div className="flex flex-wrap justify-center gap-2 max-w-2xl">
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    onClick={() => sendMessage(s)}
                    className="rounded-full border border-[var(--border)] bg-[var(--surface-muted)]/60 px-3.5 py-1.5 text-xs hover:bg-[var(--surface-muted)] cursor-pointer"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((m, idx) => (
              <div key={idx} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                <div
                  className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap ${
                    m.role === "user"
                      ? "bg-[#0B1F3A] text-white"
                      : "border border-[var(--border)] bg-[var(--surface-muted)]/50 text-[var(--foreground)]"
                  }`}
                >
                  {m.content || (streaming ? "Checking verified rules…" : "")}
                  {m.role === "assistant" && m.provider_used && (
                    <div className="mt-2 pt-2 border-t border-[var(--border)] flex flex-wrap items-center gap-2 text-[11px] text-[var(--foreground-muted)]">
                      <Badge variant="neutral">{m.provider_used}</Badge>
                      {m.citations?.slice(0, 3).map((c) => (
                        <a
                          key={c.title}
                          href={c.official_url || "#"}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-0.5 text-emerald-700 dark:text-emerald-400 hover:underline"
                        >
                          {c.notification_number || c.title.slice(0, 24)} <ExternalLink className="h-3 w-3" />
                        </a>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage(input);
          }}
          className="border-t border-[var(--border)] p-3 flex gap-2 bg-[var(--surface)]"
        >
          <Input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={lang === "hi" ? "अपना कर या बिल प्रश्न पूछें…" : "Ask about GST rates, charges, or your attached bill…"}
            disabled={streaming}
          />
          <Button type="submit" variant="emerald" disabled={streaming || !input.trim()}>
            <Send className="h-4 w-4" />
          </Button>
        </form>
      </Card>
    </div>
  );
}

export default function AssistantPage() {
  return (
    <Suspense fallback={null}>
      <AssistantInner />
    </Suspense>
  );
}
