export type ChannelType = "SMS" | "MISSED_CALL" | "EMULATOR";
export type LangMode = "mr-latn" | "hi-latn" | "en" | "mr-deva" | "hi-deva";

export interface WebhookPayload {
  phone: string;
  channel: ChannelType;
  text: string;
  lang: LangMode;
  simulate_rupee_trap: boolean;
}

export interface WebhookResponse {
  status: string;
  trace_id: string;
  sqs_message_id: string;
}

export interface TraceItem {
  PK: string;
  SK: string;
  trace_id: string;
  channel: ChannelType;
  phone_masked: string;
  raw_query: string;
  intent: "MANDI" | "RAIL" | "WATER" | "ASK";
  reply: string;
  raw_llm_reply?: string;
  cache_hit: boolean;
  encoding: "GSM-7" | "UCS-2";
  units: number;
  segments: number;
  raw_encoding?: "GSM-7" | "UCS-2";
  raw_segments?: number;
  saved_segments_vs_raw?: number;
  tokens: number;
  latency_ms: number;
  cost_inr: number;
  status: string;
  pipeline_steps?: string[];
  mandi_record?: {
    source: string;
    market: string;
    commodity: string;
    arrival_date?: string;
    modal_price?: string;
  };
}

export interface TelemetryStats {
  total_queries: number;
  cache_hit_rate: number;
  avg_latency_ms: number;
  total_segments_saved: number;
  estimated_aws_cost_inr: number;
}

export interface TracesResponse {
  date: string;
  traces: TraceItem[];
  stats: TelemetryStats;
}

export interface HealthResponse {
  status: string;
  region: string;
  sms_mode: string;
  model?: string;
}

export const API_BASE_URL = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");
export const isLiveAwsConfigured = Boolean(API_BASE_URL);

// Local preview store used ONLY when VITE_API_URL is unset
const localTraces: TraceItem[] = [];
const localCache = new Map<string, TraceItem>();

export async function fetchHealth(): Promise<HealthResponse> {
  if (!API_BASE_URL) {
    return {
      status: "ok",
      region: "ap-south-1 (local-sim)",
      sms_mode: "EMULATOR_ONLY",
      model: "apac.amazon.nova-micro-v1:0",
    };
  }
  const res = await fetch(`${API_BASE_URL}/health`);
  if (!res.ok) throw new Error(`Health check failed: ${res.status}`);
  return res.json();
}

export async function fetchTraces(limit = 20): Promise<TracesResponse> {
  if (!API_BASE_URL) {
    const total = localTraces.length;
    const hits = localTraces.filter((t) => t.cache_hit).length;
    const avgLatency = total
      ? Math.round(localTraces.reduce((a, b) => a + b.latency_ms, 0) / total)
      : 0;
    const saved = localTraces.reduce((a, b) => a + (b.saved_segments_vs_raw || 0), 0);
    const cost = Number(localTraces.reduce((a, b) => a + b.cost_inr, 0).toFixed(5));
    return {
      date: new Date().toISOString().slice(0, 10),
      traces: [...localTraces].slice(0, limit),
      stats: {
        total_queries: total,
        cache_hit_rate: total ? Number(((hits / total) * 100).toFixed(1)) : 0,
        avg_latency_ms: avgLatency,
        total_segments_saved: saved,
        estimated_aws_cost_inr: cost,
      },
    };
  }

  const res = await fetch(`${API_BASE_URL}/traces?limit=${limit}`);
  if (!res.ok) throw new Error(`Failed to fetch traces: ${res.status}`);
  return res.json();
}

export async function sendWebhook(payload: WebhookPayload): Promise<WebhookResponse> {
  if (!API_BASE_URL) {
    const traceId = Math.random().toString(16).slice(2, 14);
    const cmd = payload.text.toUpperCase();
    const isDeva = payload.lang.endsWith("-deva");
    let intent: TraceItem["intent"] = "ASK";
    let reply = "PM-KISAN: Rs 6000/yr (3 installments). Complete e-KYC at CSC. -MCC";
    let rawLlm = "PM-KISAN: ₹6000/yr (3 installments). Complete e-KYC at CSC.";

    if (cmd === "FOLLOWUP PM_KISAN HOW MUCH") {
      reply = "PM-KISAN: Eligible families receive Rs6000/year in 3 instalments of Rs2000. Source: pmkisan.gov.in. -MCC";
      rawLlm = reply;
    } else if (cmd === "FOLLOWUP PM_KISAN HOW DO I APPLY") {
      reply = "PM-KISAN: Use New Farmer Registration at pmkisan.gov.in or ask a Common Service Centre (CSC) for help. -MCC";
      rawLlm = reply;
    } else if (cmd.includes("KANDA") || cmd.includes("MANDI") || cmd === "1") {
      intent = "MANDI";
      reply = isDeva
        ? "लासलगाव कांदा: दर ₹2150/क्विं (1800-2400). -MCC"
        : "Lasalgaon Onion (26/11): Modal Rs2150/qtl (Min Rs1800, Max Rs2400). -MCC";
      rawLlm = isDeva
        ? "लासलगाव कांदा बाजारभाव: सरासरी दर ₹2150 प्रति क्विंटल (किमान ₹1800, कमाल ₹2400). कालपेक्षा +₹120."
        : "Lasalgaon Onion (26/11): Modal ₹2150/qtl (Min ₹1800, Max ₹2400). Kalpeksha +₹120.";
    } else if (cmd.includes("RAIL") || cmd.includes("TRAIN") || cmd === "2") {
      intent = "RAIL";
      reply = isDeva
        ? "ठाणे-CSMT: 8 मिनिट उशीर. पुढची फास्ट 08:47 AM PF4. -MCC"
        : "Central Rail (Thane-CSMT): 8m delay near Mulund. Next Fast: 08:47 AM PF 4. -MCC";
      rawLlm = isDeva
        ? "ठाणे-CSMT मध्य रेल्वे: मुलुंडजवळ 8 मिनिटे उशीर. पुढची फास्ट 08:47 AM PF 4 वर."
        : "Central Rail (Thane–CSMT): 8m delay near Mulund. Next Fast: 08:47 AM PF 4 🚆.";
    } else if (cmd.includes("WATER") || cmd.includes("PANI") || cmd === "3") {
      intent = "WATER";
      reply = isDeva
        ? "प्रभाग 4 पाणी: 6:30-8:30 AM. शुक्रवारी 10% कपात. -MCC"
        : "TMC Ward 4 (Wagle): Supply 6:30-8:30 AM. Alert: 10% cut Fri 10AM-4PM. -MCC";
      rawLlm = isDeva
        ? "प्रभाग 4 वागळे इस्टेट पाणीपुरवठा: सकाळी 6:30-8:30. शुक्रवारी 10% पाणी कपात."
        : "TMC Ward 4 (Wagle): Supply 6:30–8:30 AM. Alert: 10% cut Fri 10AM–4PM.";
    }

    const cacheKey = `${cmd}:${payload.lang}`;
    const existing = !payload.simulate_rupee_trap ? localCache.get(cacheKey) : undefined;
    const cacheHit = Boolean(existing);
    const savedSegs = payload.simulate_rupee_trap || isDeva ? (isDeva ? 2 : 1) : 0;

    const item: TraceItem = {
      PK: `TRACE#${new Date().toISOString().slice(0, 10)}`,
      SK: `TS#${Date.now()}#${traceId.slice(0, 8)}`,
      trace_id: traceId,
      channel: payload.channel,
      phone_masked: "+91****0000",
      raw_query: payload.text,
      intent,
      reply: existing ? existing.reply : reply,
      raw_llm_reply: payload.simulate_rupee_trap ? rawLlm : existing?.raw_llm_reply ?? rawLlm,
      cache_hit: cacheHit,
      encoding: isDeva ? "UCS-2" : "GSM-7",
      units: (existing ? existing.reply : reply).length,
      segments: 1,
      raw_encoding: payload.simulate_rupee_trap || isDeva ? "UCS-2" : "GSM-7",
      raw_segments: payload.simulate_rupee_trap ? 2 : isDeva ? 3 : 1,
      saved_segments_vs_raw: savedSegs,
      tokens: cacheHit ? 0 : 412,
      latency_ms: cacheHit ? 118 : 1340,
      cost_inr: cacheHit ? 0.00054 : 0.0028,
      status: "EMULATOR_ONLY",
      pipeline_steps: cacheHit
        ? ["API_GW", "SQS", "LAMBDA", "DDB_HIT", "GSM_GUARD", "SMS_OUT"]
        : ["API_GW", "SQS", "LAMBDA", "DDB_MISS", "BEDROCK", "GSM_GUARD", "SMS_OUT"],
    };

    localTraces.unshift(item);
    if (!existing) localCache.set(cacheKey, item);
    return { status: "QUEUED", trace_id: traceId, sqs_message_id: `local-${traceId}` };
  }

  const res = await fetch(`${API_BASE_URL}/webhook`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(`Webhook failed (${res.status}): ${errText}`);
  }
  return res.json();
}
