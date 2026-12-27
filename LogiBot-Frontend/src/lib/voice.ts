/**
 * Voice client for LogiBot.
 *
 * Always-on microphone: a ScriptProcessor measures loudness per frame and a
 * small energy VAD decides when the user starts/stops speaking. The captured
 * utterance is resampled to 16 kHz mono WAV and sent to the backend WebSocket
 * for Whisper transcription. Replies come back as WAV files played through an
 * <audio> element; capture is paused while LogiBot talks.
 */

export type VoiceStatus =
  | "idle"
  | "connecting"
  | "listening"
  | "capturing"
  | "thinking"
  | "speaking"
  | "error";

export interface VoiceMessage {
  id: string;
  role: "user" | "assistant" | "system";
  text: string;
  at: number;
  audioUrl?: string;
}

export interface VoiceState {
  status: VoiceStatus;
  connected: boolean;
  listening: boolean;
  level: number; // 0..1 mic level
  messages: VoiceMessage[];
  partial: string; // live transcript while the user is still speaking
  error: string | null;
  muted: boolean;
}

const API_KEY = process.env.NEXT_PUBLIC_LOGIBOT_API_KEY ?? "";
const BACKEND = process.env.NEXT_PUBLIC_LOGIBOT_API ?? "http://127.0.0.1:8000";

const FRAME_SAMPLES = 1024;
const SPEECH_ON = 0.03;
const SPEECH_OFF = 0.016;
const SILENCE_MS = 800;
const MIN_SPEECH_MS = 300;
const MAX_SPEECH_MS = 12000;
// While the user is still talking, send the utterance-so-far every ~700 ms so
// the server can transcribe it on the fast model and stream live text back.
const PARTIAL_INTERVAL_MS = 700;
const PARTIAL_MIN_SPEECH_MS = 350;
// Talking over LogiBot: louder than its own echoes (echo cancellation is on),
// held briefly so a cough doesn't cut her off.
const BARGE_IN_ON = 0.055;
const BARGE_IN_MS = 220;
// Noise floor: rolling average of non-speech frames. Speech must clear it by
// a margin, otherwise room hum / mic hiss triggers empty captures.
const NOISE_ADAPT = 0.002;
const SPEECH_MARGIN = 2.2;

interface Handlers {
  onState: (patch: Partial<VoiceState>) => void;
  onMessage: (message: VoiceMessage) => void;
}

let counter = 0;
const nextId = () => `m${++counter}`;

export class VoiceClient {
  private ws: WebSocket | null = null;
  private stream: MediaStream | null = null;
  private ctx: AudioContext | null = null;
  private node: ScriptProcessorNode | null = null;
  private source: MediaStreamAudioSourceNode | null = null;

  private handlers: Handlers;
  private speaking = false;
  private muted = false;

  private capturing = false;
  private speechStart = 0;
  private lastSpeechAt = 0;
  private chunks: Float32Array[] = [];
  private noiseFloor = 0.006;
  private lastPartialAt = 0;
  private partialSeq = 0;
  private bargeStart = 0;
  private ignoreChunks = false;

  private audioEl: HTMLAudioElement | null = null;
  private pendingText: string | null = null;
  // Sentence-sized clips streamed while the reply is still being generated.
  private audioQueue: string[] = [];
  private playing = false;

  constructor(handlers: Handlers) {
    this.handlers = handlers;
    if (typeof window !== "undefined") {
      this.audioEl = new Audio();
      this.audioEl.autoplay = true;
      this.audioEl.onended = () => this.playNextChunk();
    }
  }

  private wsUrl() {
    const base = new URL(BACKEND);
    base.protocol = base.protocol === "https:" ? "wss:" : "ws:";
    base.pathname = "/api/ws/voice";
    if (API_KEY) base.searchParams.set("api_key", API_KEY);
    return base.toString();
  }

  private apiUrl(path: string) {
    return `${BACKEND}${path}`;
  }

  async connect() {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) return;
    this.handlers.onState({ status: "connecting", error: null });

    await new Promise<void>((resolve, reject) => {
      const ws = new WebSocket(this.wsUrl());
      this.ws = ws;
      ws.onopen = () => {
        this.handlers.onState({ connected: true });
        resolve();
      };
      ws.onerror = () => {
        this.handlers.onState({
          error: "Cannot reach LoGi. Is the server running?",
          status: "error",
          connected: false,
        });
        reject(new Error("ws error"));
      };
      ws.onclose = () => {
        this.handlers.onState({ connected: false });
        if (!this.ctx) this.handlers.onState({ status: "idle" });
      };
      ws.onmessage = (ev) => this.onWsMessage(ev);
    });
  }

  async startMic() {
    if (this.ctx) return;
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: {
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: true,
        channelCount: 1,
      },
      video: false,
    });
    this.stream = stream;

    const ctx = new AudioContext();
    this.ctx = ctx;
    const source = ctx.createMediaStreamSource(stream);
    this.source = source;

    const node = ctx.createScriptProcessor(FRAME_SAMPLES, 1, 1);
    this.node = node;
    node.onaudioprocess = (e) => this.onFrame(e.inputBuffer.getChannelData(0));
    source.connect(node);
    node.connect(ctx.destination);

    this.handlers.onState({ status: "listening", listening: true, error: null });
  }

  stopMic() {
    this.node?.disconnect();
    this.source?.disconnect();
    this.ctx?.close();
    this.stream?.getTracks().forEach((t) => t.stop());
    this.node = null;
    this.source = null;
    this.ctx = null;
    this.stream = null;
    this.resetCapture();
    this.handlers.onState({ listening: false, status: "idle", level: 0 });
  }

  setMuted(muted: boolean) {
    this.muted = muted;
    if (muted) this.resetCapture();
    this.handlers.onState({ muted });
  }

  private resetCapture() {
    this.capturing = false;
    this.chunks = [];
    this.speechStart = 0;
    this.lastSpeechAt = 0;
    this.lastPartialAt = 0;
  }

  private onFrame(input: Float32Array) {
    if (this.muted) {
      if (this.capturing) this.resetCapture();
      return;
    }

    let sum = 0;
    for (let i = 0; i < input.length; i++) sum += input[i] * input[i];
    const rms = Math.sqrt(sum / input.length);
    this.handlers.onState({ level: Math.min(1, rms * 12) });

    const now = performance.now();
    if (this.speaking || this.playing) {
      // Barge-in: the user talks over LogiBot → stop playback at once.
      if (rms > BARGE_IN_ON) {
        if (!this.bargeStart) this.bargeStart = now;
        if (now - this.bargeStart >= BARGE_IN_MS) this.interrupt();
      } else {
        this.bargeStart = 0;
      }
      if (this.capturing) this.resetCapture();
      return;
    }
    this.bargeStart = 0;

    const threshold = Math.max(SPEECH_ON, this.noiseFloor * SPEECH_MARGIN);
    if (rms < threshold) {
      // Track the ambient level slowly so a noisy room raises the bar.
      this.noiseFloor = this.noiseFloor * (1 - NOISE_ADAPT) + rms * NOISE_ADAPT;
    }
    if (!this.capturing) {
      if (rms > threshold) {
        this.capturing = true;
        this.speechStart = now;
        this.lastSpeechAt = now;
        this.chunks = [new Float32Array(input)];
        this.handlers.onState({ status: "capturing" });
      }
      return;
    }

    this.chunks.push(new Float32Array(input));
    if (rms > Math.min(SPEECH_OFF, threshold)) this.lastSpeechAt = now;

    const speakingFor = now - this.speechStart;
    if (
      rms > Math.min(SPEECH_OFF, threshold) &&
      speakingFor >= PARTIAL_MIN_SPEECH_MS &&
      now - this.lastPartialAt >= PARTIAL_INTERVAL_MS
    ) {
      this.lastPartialAt = now;
      this.sendPartial();
    }

    const silentFor = now - this.lastSpeechAt;
    if ((silentFor > SILENCE_MS && speakingFor >= MIN_SPEECH_MS) || speakingFor > MAX_SPEECH_MS) {
      this.finishCapture();
    }
  }

  private sendPartial() {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN || !this.chunks.length) return;
    const sampleRate = this.ctx?.sampleRate ?? 48000;
    const merged = mergeChunks(this.chunks);
    const wav = encodeWav(merged, sampleRate, 16000);
    this.ws.send(
      JSON.stringify({
        type: "partial",
        seq: ++this.partialSeq,
        filename: "partial.wav",
        data: base64FromBytes(wav),
      }),
    );
  }

  private finishCapture() {
    const chunks = this.chunks;
    const sampleRate = this.ctx?.sampleRate ?? 48000;
    this.resetCapture();

    if (!chunks.length || !this.ws || this.ws.readyState !== WebSocket.OPEN) return;

    const merged = mergeChunks(chunks);

    // Drop utterances that are mostly silence (pure noise capture).
    let peak = 0;
    for (let i = 0; i < merged.length; i++) peak = Math.max(peak, Math.abs(merged[i]));
    if (peak < 0.02) {
      this.handlers.onState({ status: this.ctx ? "listening" : "idle" });
      return;
    }

    const wav = encodeWav(merged, sampleRate, 16000);
    this.handlers.onState({ status: "thinking", error: null, partial: "" });
    this.ws.send(
      JSON.stringify({ type: "audio", filename: "recording.wav", data: base64FromBytes(wav) }),
    );
  }

  sendText(text: string) {
    const trimmed = text.trim();
    if (!trimmed || !this.ws || this.ws.readyState !== WebSocket.OPEN) return;
    this.pendingText = trimmed;
    this.handlers.onState({ status: "thinking", error: null, partial: "" });
    this.ws.send(JSON.stringify({ type: "text", text: trimmed, speak: true }));
  }

  private onWsMessage(ev: MessageEvent) {
    let msg: { type: string; [k: string]: unknown };
    try {
      msg = JSON.parse(ev.data as string);
    } catch {
      return;
    }

    if (msg.type === "ready") {
      this.handlers.onState({ connected: true });
      return;
    }

    if (msg.type === "status") {
      const stage = String(msg.stage ?? "");
      if (stage === "speaking") this.handlers.onState({ status: "speaking" });
      else this.handlers.onState({ status: "thinking" });
      return;
    }

    if (msg.type === "error") {
      this.handlers.onState({
        error: String(msg.detail ?? "Something went wrong."),
        status: this.ctx ? "listening" : "idle",
      });
      return;
    }

    if (msg.type === "event") {
      if (msg.reminder) this.pushMessage("system", `Reminder: ${String(msg.message ?? "")}`);
      else if (msg.briefing) this.pushMessage("system", "Your daily briefing is ready.");
      return;
    }

    if (msg.type === "partial") {
      const text = String(msg.text ?? "");
      if (text) this.handlers.onState({ partial: text });
      return;
    }

    if (msg.type === "speech_chunk") {
      const chunk = msg as { audio_url?: string };
      if (chunk.audio_url && !this.ignoreChunks) this.enqueueAudio(chunk.audio_url);
      return;
    }

    if (msg.type === "transcription") {
      this.ignoreChunks = false;
      return;
    }

    if (msg.type === "reply") {
      const spoken = String(msg.transcription ?? "").trim();
      if (spoken && spoken !== this.pendingText) {
        this.pushMessage("user", spoken);
      } else if (this.pendingText) {
        this.pushMessage("user", this.pendingText);
      }
      this.pendingText = null;
      this.ignoreChunks = false;
      this.handlers.onState({ partial: "" });

      const reply = String(msg.bot_reply ?? "");
      const speech = msg.speech as { audio_url?: string } | null;
      this.pushMessage("assistant", reply, speech?.audio_url);
      // Chunks were already played as they streamed in; only use the single
      // file fallback when the server sent none.
      if (!msg.streamed_audio) this.playReply(speech?.audio_url);
    }
  }

  private interrupt() {
    this.bargeStart = 0;
    this.ignoreChunks = true;
    this.playing = false;
    this.speaking = false;
    this.audioQueue = [];
    if (this.audioEl) {
      this.audioEl.pause();
      this.audioEl.removeAttribute("src");
    }
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ type: "interrupt" }));
    }
    this.handlers.onState({ status: "listening", partial: "" });
  }

  private enqueueAudio(audioUrl: string) {
    this.audioQueue.push(audioUrl.startsWith("http") ? audioUrl : `${BACKEND}${audioUrl}`);
    if (!this.playing) this.playNextChunk();
  }

  private playNextChunk() {
    if (!this.audioEl) return;
    const next = this.audioQueue.shift();
    if (!next) {
      this.playing = false;
      this.onSpeechEnd();
      return;
    }
    this.playing = true;
    this.speaking = true;
    this.handlers.onState({ status: "speaking" });
    this.audioEl.src = next;
    this.audioEl.play().catch(() => this.playNextChunk());
  }

  private pushMessage(role: VoiceMessage["role"], text: string, audioUrl?: string) {
    if (!text.trim()) return;
    this.handlers.onMessage({ id: nextId(), role, text, at: Date.now(), audioUrl });
  }

  private playReply(audioUrl?: string) {
    if (!audioUrl || !this.audioEl) {
      this.onSpeechEnd();
      return;
    }
    this.speaking = true;
    this.handlers.onState({ status: "speaking" });
    this.audioEl.src = audioUrl.startsWith("http") ? audioUrl : `${BACKEND}${audioUrl}`;
    this.audioEl.play().catch(() => this.onSpeechEnd());
  }

  private onSpeechEnd() {
    this.speaking = false;
    if (this.pendingText !== null) return;
    this.handlers.onState({ status: this.ctx ? "listening" : "idle" });
  }

  disconnect() {
    this.speaking = true; // suppress the onended handler
    this.audioQueue = [];
    this.stopMic();
    this.ws?.close();
    this.ws = null;
    this.audioEl?.pause();
    this.handlers.onState({ connected: false, status: "idle" });
  }
}

function mergeChunks(chunks: Float32Array[]): Float32Array {
  const total = chunks.reduce((n, c) => n + c.length, 0);
  const merged = new Float32Array(total);
  let offset = 0;
  for (const c of chunks) {
    merged.set(c, offset);
    offset += c.length;
  }
  return merged;
}

/** Linear-interpolated downsample + 16-bit PCM WAV encoder. */
function encodeWav(samples: Float32Array, inRate: number, outRate: number): Uint8Array {
  const ratio = inRate / outRate;
  const outLen = Math.floor(samples.length / ratio);
  const out = new Int16Array(outLen);

  for (let i = 0; i < outLen; i++) {
    const pos = i * ratio;
    const idx = Math.floor(pos);
    const frac = pos - idx;
    const a = samples[idx] ?? 0;
    const b = samples[idx + 1] ?? a;
    const s = a + (b - a) * frac;
    out[i] = Math.max(-1, Math.min(1, s)) * 0x7fff;
  }

  const bytesPerSample = 2;
  const dataSize = outLen * bytesPerSample;
  const buffer = new ArrayBuffer(44 + dataSize);
  const view = new DataView(buffer);
  const writeStr = (offset: number, s: string) => {
    for (let i = 0; i < s.length; i++) view.setUint8(offset + i, s.charCodeAt(i));
  };

  writeStr(0, "RIFF");
  view.setUint32(4, 36 + dataSize, true);
  writeStr(8, "WAVE");
  writeStr(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true); // PCM
  view.setUint16(22, 1, true); // mono
  view.setUint32(24, outRate, true);
  view.setUint32(28, outRate * bytesPerSample, true);
  view.setUint16(32, bytesPerSample, true);
  view.setUint16(34, 16, true);
  writeStr(36, "data");
  view.setUint32(40, dataSize, true);

  let p = 44;
  for (let i = 0; i < outLen; i++) {
    view.setInt16(p, out[i], true);
    p += 2;
  }
  return new Uint8Array(buffer);
}

function base64FromBytes(bytes: Uint8Array): string {
  let binary = "";
  const CHUNK = 0x8000;
  for (let i = 0; i < bytes.length; i += CHUNK) {
    binary += String.fromCharCode(...bytes.subarray(i, i + CHUNK));
  }
  return btoa(binary);
}
