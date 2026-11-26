import { useState } from "react";
import { motion } from "framer-motion";
import {
  Activity,
  BarChart3,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Cpu,
  Database,
  ShieldCheck,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { CostBenchmarkChart } from "@/components/CostBenchmarkChart";
import type { TelemetryStats, TraceItem } from "@/lib/api";

interface TelemetryConsoleProps {
  traces: TraceItem[];
  stats: TelemetryStats;
  smsMode: string;
}

function TraceCard({ trace }: { trace: TraceItem }) {
  const [expanded, setExpanded] = useState(Boolean(trace.saved_segments_vs_raw && trace.saved_segments_vs_raw > 0));
  const maxUnits = trace.encoding === "GSM-7" ? 160 : 70;
  const savedSegs = trace.saved_segments_vs_raw ?? 0;

  return (
    <motion.div
      initial={{ opacity: 0, y: -8 }}
      animate={{ opacity: 1, y: 0 }}
      className="rounded-xl border border-slate-800 bg-slate-950/80 p-3.5 transition hover:border-slate-700"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          <Badge variant="aws" className="font-mono">
            {trace.intent}
          </Badge>
          {trace.cache_hit ? (
            <Badge variant="emerald">
              <Database className="h-3 w-3" />
              CACHE HIT • 0 Tokens
            </Badge>
          ) : (
            <Badge variant="amber">
              <Sparkles className="h-3 w-3" />
              {trace.tokens > 0 ? `BEDROCK • ${trace.tokens} Tok` : "FORMATTED WITHOUT BEDROCK"}
            </Badge>
          )}
          <Badge variant={trace.encoding === "GSM-7" ? "emerald" : "cyan"}>
            {trace.encoding} • {trace.units}/{maxUnits} • {trace.segments}/1 Seg
          </Badge>
          {savedSegs > 0 && (
            <Badge variant="rose">
              <ShieldCheck className="h-3 w-3" />
              Saved {savedSegs} Seg{savedSegs > 1 ? "s" : ""} (₹-Trap Blocked)
            </Badge>
          )}
        </div>
        <div className="flex items-center gap-2 font-mono text-[11px] text-slate-400">
          <span>{trace.latency_ms}ms</span>
          <span>•</span>
          <span className="text-emerald-400">₹{Number(trace.cost_inr).toFixed(4)}</span>
        </div>
      </div>

      <div className="mt-2.5 flex items-baseline justify-between gap-2 text-xs">
        <span className="font-mono text-slate-400">
          [{trace.channel}] <strong className="text-slate-200">{trace.raw_query}</strong>
        </span>
        <span className="font-mono text-[10px] text-slate-500">ID: {trace.trace_id}</span>
      </div>

      <p className="mt-1.5 rounded-lg border border-slate-800/80 bg-slate-900/70 px-3 py-2 font-mono text-xs text-emerald-300">
        {trace.reply}
      </p>

      {trace.mandi_record && (
        <p className="mt-1.5 text-xs text-slate-400">
          {trace.mandi_record.source === "DATA_GOV_IN_LIVE"
            ? "AGMARKNET"
            : trace.mandi_record.source === "AGMARKNET_FALLBACK"
              ? "Sample record"
              : "Price unavailable"}
          {" · "}{trace.mandi_record.market} {trace.mandi_record.commodity}
          {trace.mandi_record.arrival_date && ` · ${trace.mandi_record.arrival_date}`}
          {trace.mandi_record.modal_price && ` · Modal Rs${trace.mandi_record.modal_price}/qtl`}
        </p>
      )}

      {trace.raw_llm_reply && (
        <div className="mt-2">
          <button
            type="button"
            onClick={() => setExpanded((v) => !v)}
            className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-400 hover:text-slate-200"
          >
            {expanded ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
            Before vs. After GSM-7 Guard Proof
          </button>
          {expanded && (
            <div className="mt-1.5 grid gap-2 rounded-lg border border-slate-800 bg-slate-900/50 p-2.5 text-[11px] sm:grid-cols-2">
              <div>
                <div className="mb-1 flex items-center gap-1 font-semibold text-rose-400">
                  <ShieldAlert className="h-3 w-3" />
                  Raw Unsanitized ({trace.raw_encoding || "UCS-2"} • {trace.raw_segments || 2} Seg)
                </div>
                <p className="font-mono text-slate-400 break-words">{trace.raw_llm_reply}</p>
              </div>
              <div>
                <div className="mb-1 flex items-center gap-1 font-semibold text-emerald-400">
                  <CheckCircle2 className="h-3 w-3" />
                  Guarded Output ({trace.encoding} • {trace.segments} Seg)
                </div>
                <p className="font-mono text-emerald-300 break-words">{trace.reply}</p>
              </div>
            </div>
          )}
        </div>
      )}
    </motion.div>
  );
}

export function TelemetryConsole({ traces, stats, smsMode }: TelemetryConsoleProps) {
  return (
    <Tabs defaultValue="traces" className="w-full">
      <TabsList className="grid w-full grid-cols-3">
        <TabsTrigger value="traces">
          <Activity className="h-3.5 w-3.5" />
          Live Execution Traces
        </TabsTrigger>
        <TabsTrigger value="economics">
          <BarChart3 className="h-3.5 w-3.5" />
          Unit Economics
        </TabsTrigger>
        <TabsTrigger value="architecture">
          <Cpu className="h-3.5 w-3.5" />
          TRAI DLT & AWS Spec
        </TabsTrigger>
      </TabsList>

      <TabsContent value="traces">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle>DynamoDB Live Telemetry Stream (TRACE#)</CardTitle>
            <span className="font-mono text-[11px] text-slate-400">
              {traces.length} recent queries • {stats.total_segments_saved} segments saved
            </span>
          </CardHeader>
          <CardContent>
            {traces.length === 0 ? (
              <div className="flex h-[360px] flex-col items-center justify-center rounded-xl border border-dashed border-slate-800 text-center">
                <Activity className="mb-2 h-8 w-8 text-slate-600" />
                <p className="text-sm font-medium text-slate-300">No execution traces yet</p>
                <p className="mt-1 max-w-sm text-xs text-slate-500">
                  Click any 1-Click Judge Preset or "Give Missed Call (₹0)" on the feature phone to
                  trigger the live ap-south-1 serverless pipeline.
                </p>
              </div>
            ) : (
              <ScrollArea className="h-[460px] pr-3">
                <div className="space-y-3">
                  {traces.map((trace) => (
                    <TraceCard key={trace.SK || trace.trace_id} trace={trace} />
                  ))}
                </div>
              </ScrollArea>
            )}
          </CardContent>
        </Card>
      </TabsContent>

      <TabsContent value="economics">
        <CostBenchmarkChart stats={stats} />
      </TabsContent>

      <TabsContent value="architecture">
        <div className="grid gap-4 md:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle>Dual-Mode Telecom Strategy (SMS_MODE={smsMode})</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2.5 text-xs text-slate-300">
              <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-2.5">
                <span className="font-mono font-semibold text-[#FF9900]">1. EMULATOR_ONLY (Default)</span>
                <p className="mt-0.5 text-slate-400">
                  Public CloudFront demo with zero login wall. Logs full GSM-7 & Bedrock traces to DynamoDB.
                </p>
              </div>
              <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-2.5">
                <span className="font-mono font-semibold text-emerald-400">2. TEXTBEE_P2P (Demo Day SIM)</span>
                <p className="mt-0.5 text-slate-400">
                  Zero-DLT live cellular SMS via Android SIM gateway webhook to any physical keypad phone.
                </p>
              </div>
              <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-2.5">
                <span className="font-mono font-semibold text-cyan-400">3. SNS_DLT (Production India)</span>
                <p className="mt-0.5 text-slate-400">
                  24×7 Service Implicit DLT route injecting AWS.MM.SMS.EntityId & TemplateId attributes.
                </p>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Post-July 2025 AWS Free Plan Compliance</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-xs text-slate-300">
              <ul className="space-y-1.5 font-mono text-[11px] text-slate-300">
                <li>• Region: ap-south-1 (Mumbai) — 100% VPC-free, zero public IPv4 ($0/day)</li>
                <li>• Compute: Python 3.12 Arm64 Graviton2 Lambdas (ReservedConcurrency=10)</li>
                <li>• AI: Bedrock apac.amazon.nova-micro-v1:0 (temp=0.1, maxTokens=90)</li>
                <li>• State: DynamoDB PAY_PER_REQUEST + TTL (6h Mandi / 15m Rail / 12h Water)</li>
                <li>• Edge: S3 Private Bucket + CloudFront OAC (HTTPS redirect, zero login)</li>
                <li>• Abuse Guard: Atomic DDB rate limit (&lt;=15 queries/day per real E.164)</li>
              </ul>
            </CardContent>
          </Card>
        </div>
      </TabsContent>
    </Tabs>
  );
}
