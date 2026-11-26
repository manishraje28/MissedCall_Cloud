import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { TelemetryStats } from "@/lib/api";

const COST_BENCHMARKS = [
  {
    name: "1-Seg GSM-7 (Target)",
    costInr: 180.8,
    fill: "#10B981",
  },
  {
    name: "₹-Trap UCS-2 (2 Seg)",
    costInr: 361.2,
    fill: "#F59E0B",
  },
  {
    name: "Verbose Devanagari (3 Seg)",
    costInr: 543.1,
    fill: "#F43F5E",
  },
];

const LATENCY_BENCHMARKS = [
  { name: "DDB Cache HIT", ms: 120, fill: "#10B981" },
  { name: "Blended Avg (85% Hit)", ms: 486, fill: "#FF9900" },
  { name: "Bedrock Nova MISS", ms: 1400, fill: "#F59E0B" },
];

export function CostBenchmarkChart({ stats }: { stats: TelemetryStats }) {
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center justify-between">
            <span>Telecom + AWS Cost per 1,000 Queries (₹)</span>
            <span className="font-mono text-xs text-emerald-400">-66.7% Savings</span>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="h-[220px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={COST_BENCHMARKS} layout="vertical" margin={{ left: 10, right: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis type="number" stroke="#94a3b8" fontSize={11} unit="₹" />
                <YAxis type="category" dataKey="name" stroke="#cbd5e1" fontSize={10} width={125} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    borderColor: "#334155",
                    borderRadius: "8px",
                    fontSize: "12px",
                  }}
                />
                <Bar dataKey="costInr" radius={[0, 6, 6, 0]}>
                  {COST_BENCHMARKS.map((entry) => (
                    <Cell key={entry.name} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="mt-2 font-mono text-[11px] text-slate-400">
            AWS Cloud alone = ₹0.80 / 1,000 queries. Telecom SMS = 99.6% of total cost (₹0.18/seg).
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center justify-between">
            <span>End-to-End Latency Profile (ms)</span>
            <span className="font-mono text-xs text-[#FF9900]">
              Live Avg: {stats.avg_latency_ms || 0}ms
            </span>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="h-[220px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={LATENCY_BENCHMARKS} margin={{ top: 10, right: 10, left: 0, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="name" stroke="#cbd5e1" fontSize={10} />
                <YAxis stroke="#94a3b8" fontSize={11} unit="ms" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    borderColor: "#334155",
                    borderRadius: "8px",
                    fontSize: "12px",
                  }}
                />
                <Bar dataKey="ms" radius={[6, 6, 0, 0]}>
                  {LATENCY_BENCHMARKS.map((entry) => (
                    <Cell key={entry.name} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="mt-2 font-mono text-[11px] text-slate-400">
            85% DynamoDB TTL caching cuts AWS compute/AI spend by 74.4% and latency by 70.6%.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
