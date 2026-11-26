import { motion } from "framer-motion";
import { Cpu, Database, Globe, Layers, MessageSquare, ShieldCheck, Sparkles } from "lucide-react";
import { cn } from "@/lib/utils";
import type { TraceItem } from "@/lib/api";

interface AwsPipelineVisualizerProps {
  isRunning: boolean;
  latestTrace?: TraceItem;
}

const NODES = [
  { id: "API_GW", label: "API Gateway", sub: "HTTP API", icon: Globe },
  { id: "SQS", label: "Amazon SQS", sub: "Burst Buffer", icon: Layers },
  { id: "LAMBDA", label: "Worker", sub: "Arm64 Py3.12", icon: Cpu },
  { id: "DDB", label: "DynamoDB", sub: "TTL Cache", icon: Database },
  { id: "BEDROCK", label: "Nova Micro", sub: "APAC Profile", icon: Sparkles },
  { id: "GSM_GUARD", label: "GSM-7 Guard", sub: "1-Seg Cap", icon: ShieldCheck },
  { id: "SMS_OUT", label: "SMS Egress", sub: "DLT / TextBee", icon: MessageSquare },
];

export function AwsPipelineVisualizer({ isRunning, latestTrace }: AwsPipelineVisualizerProps) {
  const isCacheHit = latestTrace?.cache_hit ?? false;

  return (
    <div className="rounded-xl border border-slate-800/90 bg-slate-900/75 p-3.5">
      <div className="mb-2.5 flex items-center justify-between">
        <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
          Live AWS Serverless Pipeline (ap-south-1 Mumbai)
        </span>
        <span className="font-mono text-[11px] text-slate-400">
          {isRunning
            ? "Packet in flight..."
            : latestTrace
              ? isCacheHit
                ? "Cache HIT — Bedrock Bypassed (0 Tokens)"
                : "Cache MISS — Bedrock Synthesized & Cached"
              : "Idle — Ready for Query"}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 lg:grid-cols-7">
        {NODES.map((node, idx) => {
          const Icon = node.icon;
          const isSkipped = Boolean(latestTrace && !isRunning && isCacheHit && node.id === "BEDROCK");
          const isActive =
            isRunning ||
            (Boolean(latestTrace) && !isSkipped);

          return (
            <motion.div
              key={node.id}
              initial={false}
              animate={{
                scale: isRunning ? [1, 1.03, 1] : 1,
                opacity: isSkipped ? 0.45 : 1,
              }}
              transition={{
                duration: 0.9,
                repeat: isRunning ? Infinity : 0,
                delay: idx * 0.08,
              }}
              className={cn(
                "relative flex flex-col items-center rounded-lg border px-2 py-2.5 text-center transition-colors",
                isSkipped
                  ? "border-emerald-500/30 bg-emerald-950/20"
                  : isRunning
                    ? "border-[#FF9900]/70 bg-[#FF9900]/10"
                    : isActive
                      ? "border-emerald-500/40 bg-slate-950/80"
                      : "border-slate-800 bg-slate-950/60"
              )}
            >
              <Icon
                className={cn(
                  "mb-1 h-4 w-4",
                  isSkipped
                    ? "text-emerald-400/50"
                    : isRunning
                      ? "text-[#FF9900]"
                      : isActive
                        ? "text-emerald-400"
                        : "text-slate-500"
                )}
              />
              <span className="text-[11px] font-semibold text-slate-200 leading-tight">{node.label}</span>
              <span className="mt-0.5 font-mono text-[9px] text-slate-400">
                {isSkipped ? "SKIPPED (HIT)" : node.sub}
              </span>
            </motion.div>
          );
        })}
      </div>
    </div>
  );
}
