import { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Cloud, Coins, Database, Gauge, Radio } from "lucide-react";
import { Toaster, toast } from "sonner";
import { AwsPipelineVisualizer } from "@/components/AwsPipelineVisualizer";
import { FeaturePhone } from "@/components/FeaturePhone";
import { TelemetryConsole } from "@/components/TelemetryConsole";
import { Badge } from "@/components/ui/badge";
import { TooltipProvider } from "@/components/ui/tooltip";
import {
  fetchHealth,
  fetchTraces,
  isLiveAwsConfigured,
  sendWebhook,
  type ChannelType,
  type LangMode,
} from "@/lib/api";

export default function App() {
  const queryClient = useQueryClient();
  const [pendingTraceId, setPendingTraceId] = useState<string | null>(null);
  const [isRinging, setIsRinging] = useState(false);

  const healthQuery = useQuery({
    queryKey: ["health"],
    queryFn: fetchHealth,
    refetchInterval: 30000,
  });

  const tracesQuery = useQuery({
    queryKey: ["traces"],
    queryFn: () => fetchTraces(20),
    refetchInterval: pendingTraceId ? 1200 : 10000,
  });

  const traces = tracesQuery.data?.traces ?? [];
  const stats = tracesQuery.data?.stats ?? {
    total_queries: 0,
    cache_hit_rate: 0,
    avg_latency_ms: 0,
    total_segments_saved: 0,
    estimated_aws_cost_inr: 0,
  };

  useEffect(() => {
    if (pendingTraceId && traces.some((t) => t.trace_id === pendingTraceId)) {
      const matched = traces.find((t) => t.trace_id === pendingTraceId);
      setPendingTraceId(null);
      if (matched) {
        toast.success(
          matched.cache_hit
            ? `Cache HIT (${matched.latency_ms}ms) — 0 Bedrock Tokens`
            : `${matched.tokens > 0 ? "Bedrock Nova Micro" : "Formatted reply"} (${matched.latency_ms}ms worker) — 1-Seg ${matched.encoding}`,
          { description: matched.reply }
        );
      }
    }
  }, [pendingTraceId, traces]);

  const handleTrigger = async (params: {
    text: string;
    channel: ChannelType;
    lang: LangMode;
    simulateRupeeTrap: boolean;
  }) => {
    try {
      if (params.channel === "MISSED_CALL") {
        setIsRinging(true);
        await new Promise((r) => setTimeout(r, 900));
        setIsRinging(false);
      }

      const res = await sendWebhook({
        phone: "+910000000000",
        channel: params.channel,
        text: params.text,
        lang: params.lang,
        simulate_rupee_trap: params.simulateRupeeTrap,
      });

      setPendingTraceId(res.trace_id);
      await queryClient.invalidateQueries({ queryKey: ["traces"] });

      if (!isLiveAwsConfigured) {
        // Local preview resolves immediately
        setTimeout(() => {
          void queryClient.invalidateQueries({ queryKey: ["traces"] });
        }, 150);
      }
    } catch (err) {
      setIsRinging(false);
      setPendingTraceId(null);
      toast.error("Failed to dispatch query", {
        description: err instanceof Error ? err.message : "Unknown error",
      });
    }
  };

  const inbox = traces.map((t) => ({
    id: t.SK || t.trace_id,
    query: t.raw_query,
    reply: t.reply,
    meta: t.cache_hit ? "HIT" : "AI",
    channel: t.channel,
  }));

  return (
    <TooltipProvider>
      <div className="min-h-screen bg-slate-950 text-slate-100">
        <Toaster theme="dark" position="bottom-right" richColors />

        {/* Top Industrial Header Bar */}
        <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-slate-950/90 backdrop-blur-md">
          <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3">
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-[#FF9900]/40 bg-[#FF9900]/15 text-[#FF9900]">
                <Radio className="h-5 w-5" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h1 className="text-base font-bold tracking-tight text-white">MissedCall Cloud</h1>
                  <Badge variant={isLiveAwsConfigured ? "emerald" : "aws"} className="font-mono">
                    <Cloud className="h-3 w-3" />
                    {healthQuery.data?.region ?? "ap-south-1"}
                  </Badge>
                </div>
                <p className="text-xs text-slate-400">
                  Zero-Internet Serverless OS for Bharat • Techfest IIT Bombay × AWS
                </p>
              </div>
            </div>

            {/* 3 Live KPI Badges */}
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="emerald" className="px-2.5 py-1 font-mono text-xs">
                <Database className="h-3.5 w-3.5" />
                Cache Hit: {stats.cache_hit_rate}%
              </Badge>
              <Badge variant="amber" className="px-2.5 py-1 font-mono text-xs">
                <Gauge className="h-3.5 w-3.5" />
                Avg Latency: {stats.avg_latency_ms}ms
              </Badge>
              <Badge variant="aws" className="px-2.5 py-1 font-mono text-xs">
                <Coins className="h-3.5 w-3.5" />
                AWS Cost / 1K: ₹0.80
              </Badge>
            </div>
          </div>
        </header>

        {/* Main Split-Screen Workspace */}
        <main className="mx-auto grid max-w-7xl gap-6 px-4 py-6 lg:grid-cols-12">
          <section className="lg:col-span-5">
            <FeaturePhone
              onTrigger={handleTrigger}
              isPending={Boolean(pendingTraceId) || isRinging}
              isRinging={isRinging}
              latestTrace={traces[0]}
              inbox={inbox}
            />
          </section>

          <section className="flex flex-col gap-4 lg:col-span-7">
            <AwsPipelineVisualizer isRunning={Boolean(pendingTraceId)} latestTrace={traces[0]} />
            <TelemetryConsole
              traces={traces}
              stats={stats}
              smsMode={healthQuery.data?.sms_mode ?? "EMULATOR_ONLY"}
            />
          </section>
        </main>
      </div>
    </TooltipProvider>
  );
}
