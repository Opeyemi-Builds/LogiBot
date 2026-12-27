"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { VoiceClient, type VoiceMessage, type VoiceState } from "@/lib/voice";

const STATUS_LABEL: Record<string, string> = {
  idle: "Idle",
  connecting: "Connecting",
  listening: "Listening",
  capturing: "Hearing you",
  thinking: "Thinking",
  speaking: "Speaking",
  error: "Connection lost",
};

const initial: VoiceState = {
  status: "idle",
  connected: false,
  listening: false,
  level: 0,
  messages: [],
  partial: "",
  error: null,
  muted: false,
};

export default function Home() {
  const [state, setState] = useState<VoiceState>(initial);
  const [draft, setDraft] = useState("");
  const clientRef = useRef<VoiceClient | null>(null);
  const listRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const client = new VoiceClient({
      onState: (patch) => setState((s) => ({ ...s, ...patch })),
      onMessage: (m) => setState((s) => ({ ...s, messages: [...s.messages, m] })),
    });
    clientRef.current = client;
    return () => {
      client.disconnect();
      clientRef.current = null;
    };
  }, []);

  useEffect(() => {
    const el = listRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [state.messages, state.status]);

  const start = useCallback(async () => {
    const client = clientRef.current;
    if (!client) return;
    try {
      await client.connect();
      await client.startMic();
    } catch {
      /* state already carries the error */
    }
  }, []);

  const stop = useCallback(() => {
    clientRef.current?.disconnect();
    setState((s) => ({ ...s, connected: false, listening: false, status: "idle", level: 0 }));
  }, []);

  const live = state.connected && state.listening;

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!draft.trim()) return;
    clientRef.current?.sendText(draft);
    setDraft("");
  };

  const scale = 1 + Math.min(0.09, state.level * 0.09);

  return (
    <main className="stage flex h-dvh flex-col">
      {/* Header */}
      <header className="flex items-center justify-between px-6 py-4">
        <div className="flex items-center gap-3">
          <div className="h-7 w-7 rounded-full bg-gradient-to-br from-blue-400 to-indigo-700 shadow-[0_0_18px_rgba(80,120,255,0.6)]" />
          <div className="leading-tight">
            <h1 className="text-sm font-semibold tracking-tight">LogiBot</h1>
            <p className="text-[11px] text-white/40">Zymic Systems</p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <span
            className={`h-2 w-2 rounded-full ${
              live ? "bg-emerald-400 shadow-[0_0_10px_rgba(52,211,153,0.9)]" : "bg-white/20"
            }`}
          />
          <span className="text-xs text-white/50">{STATUS_LABEL[state.status] ?? state.status}</span>
        </div>
      </header>

      {/* Stage */}
      <section className="relative flex flex-1 flex-col items-center justify-center gap-8 overflow-hidden px-6">
        <button
          type="button"
          onClick={live ? stop : start}
          aria-label={live ? "Stop LogiBot" : "Wake LogiBot"}
          className="orb h-44 w-44 sm:h-52 sm:w-52 outline-none focus-visible:ring-2 focus-visible:ring-white/20"
          data-status={state.status}
          style={{ transform: `scale(${live ? scale : 1})` }}
        />

        <div className="text-center">
          <p className="text-2xl font-medium tracking-tight sm:text-3xl">
            {live ? STATUS_LABEL[state.status] : "Tap to wake"}
          </p>
          <p
            className={`mt-2 min-h-[1.25rem] text-sm ${
              state.partial ? "text-white/70" : "text-white/40"
            }`}
          >
            {state.partial ||
              (live ? "Just talk — I'll listen for when you're done." : "Always-on voice, no buttons to hold.")}
          </p>
        </div>

        {state.error && (
          <p className="max-w-md rounded-lg border border-red-400/20 bg-red-500/10 px-3 py-2 text-center text-xs text-red-200/80">
            {state.error}
          </p>
        )}
      </section>

      {/* Transcript */}
      <section className="mx-auto w-full max-w-2xl px-4">
        <div
          ref={listRef}
          className="scroll-thin max-h-[30vh] min-h-[72px] space-y-2 overflow-y-auto rounded-2xl border border-white/5 bg-white/[0.02] px-4 py-3 backdrop-blur"
        >
          {state.messages.length === 0 ? (
            <p className="text-xs text-white/25">Conversation appears here. Try “what’s on my calendar today?”</p>
          ) : (
            state.messages.map((m) => <Bubble key={m.id} message={m} />)
          )}
        </div>
      </section>

      {/* Controls */}
      <footer className="mx-auto flex w-full max-w-2xl items-center gap-2 px-4 py-4">
        <form onSubmit={submit} className="flex flex-1 items-center gap-2">
          <input
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            placeholder={live ? "Type instead, or just speak…" : "Type a message…"}
            className="flex-1 rounded-full border border-white/10 bg-white/[0.03] px-4 py-2.5 text-sm outline-none placeholder:text-white/25 focus:border-white/20"
          />
          <button
            type="submit"
            disabled={!state.connected || !draft.trim()}
            className="rounded-full bg-white px-4 py-2.5 text-sm font-medium text-black transition disabled:opacity-30"
          >
            Send
          </button>
        </form>

        {live && (
          <button
            type="button"
            onClick={() => clientRef.current?.setMuted(!state.muted)}
            className={`rounded-full border px-4 py-2.5 text-sm transition ${
              state.muted
                ? "border-amber-400/30 bg-amber-400/10 text-amber-200"
                : "border-white/10 bg-white/[0.03] text-white/60 hover:text-white"
            }`}
          >
            {state.muted ? "Muted" : "Mute"}
          </button>
        )}
      </footer>
    </main>
  );
}

function Bubble({ message }: { message: VoiceMessage }) {
  const isUser = message.role === "user";
  const isSystem = message.role === "system";
  const time = new Date(message.at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

  return (
    <div className={`message-enter flex ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[85%] rounded-2xl px-3.5 py-2 text-sm leading-relaxed ${
          isUser
            ? "bg-white/[0.08] text-white/90"
            : isSystem
              ? "border border-amber-400/20 bg-amber-400/10 text-amber-100/90"
              : "bg-blue-500/[0.12] text-white/90"
        }`}
      >
        <p className="whitespace-pre-wrap">{message.text}</p>
        <p className="mt-1 text-[10px] text-white/25">{time}</p>
      </div>
    </div>
  );
}
