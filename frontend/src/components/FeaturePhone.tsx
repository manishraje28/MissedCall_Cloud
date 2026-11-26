import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  BatteryCharging,
  PhoneCall,
  Send,
  ShieldAlert,
  Signal,
  WifiOff,
  Languages,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";
import { cn } from "@/lib/utils";
import type { ChannelType, LangMode, TraceItem } from "@/lib/api";

interface FeaturePhoneProps {
  onTrigger: (params: {
    text: string;
    channel: ChannelType;
    lang: LangMode;
    simulateRupeeTrap: boolean;
  }) => Promise<void>;
  isPending: boolean;
  isRinging: boolean;
  latestTrace?: TraceItem;
  inbox: Array<{ id: string; query: string; reply: string; meta: string; channel: string }>;
}

const PRESETS = [
  {
    id: "mandi",
    label: "🌾 Farmer: Lasalgaon Onion (Marathi)",
    command: "KANDA LASALGAON",
    defaultLang: "mr-latn" as LangMode,
  },
  {
    id: "rail",
    label: "🚆 Commuter: Thane–CSMT Rail (Hindi)",
    command: "RAIL CENTRAL",
    defaultLang: "hi-latn" as LangMode,
  },
  {
    id: "water",
    label: "💧 Resident: Ward 4 Water (English)",
    command: "PANI WARD 4",
    defaultLang: "en" as LangMode,
  },
];

const T9_KEYS = [
  { num: "1", sub: "MANDI" },
  { num: "2", sub: "RAIL" },
  { num: "3", sub: "WATER" },
  { num: "4", sub: "GHI" },
  { num: "5", sub: "JKL" },
  { num: "6", sub: "MNO" },
  { num: "7", sub: "PQRS" },
  { num: "8", sub: "TUV" },
  { num: "9", sub: "WXYZ" },
  { num: "*", sub: "SHORT" },
  { num: "0", sub: "SPACE" },
  { num: "#", sub: "ASK" },
];

export function FeaturePhone({
  onTrigger,
  isPending,
  isRinging,
  latestTrace,
  inbox,
}: FeaturePhoneProps) {
  const [smsText, setSmsText] = useState("KANDA LASALGAON");
  const [devanagari, setDevanagari] = useState(false);
  const [simulateRupeeTrap, setSimulateRupeeTrap] = useState(false);
  const [activeLang, setActiveLang] = useState<LangMode>("mr-latn");

  const resolvedLang: LangMode = devanagari
    ? activeLang.startsWith("hi")
      ? "hi-deva"
      : "mr-deva"
    : activeLang.endsWith("-deva")
      ? "mr-latn"
      : activeLang;

  const handlePreset = (preset: (typeof PRESETS)[number]) => {
    setSmsText(preset.command);
    setActiveLang(preset.defaultLang);
    const nextLang: LangMode = devanagari
      ? preset.defaultLang === "hi-latn"
        ? "hi-deva"
        : "mr-deva"
      : preset.defaultLang;
    void onTrigger({
      text: preset.command,
      channel: "EMULATOR",
      lang: nextLang,
      simulateRupeeTrap,
    });
  };

  const handleKeyPress = (num: string) => {
    if (num === "1") setSmsText("KANDA LASALGAON");
    else if (num === "2") setSmsText("RAIL CENTRAL");
    else if (num === "3") setSmsText("PANI WARD 4");
    else if (num === "#") setSmsText("ASK PM KISAN");
    else if (num === "0") setSmsText((prev) => `${prev} `);
    else setSmsText((prev) => `${prev}${num}`);
  };

  return (
    <div className="flex flex-col gap-4">
      {/* 1-Click Judge Presets */}
      <div className="rounded-xl border border-slate-800/90 bg-slate-900/70 p-3.5">
        <div className="mb-2 flex items-center justify-between">
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            1-Click Judge Presets (Under 10s Eval)
          </span>
          <Badge variant="aws">Zero-Internet OS</Badge>
        </div>
        <div className="flex flex-col gap-2">
          {PRESETS.map((preset) => (
            <motion.button
              key={preset.id}
              whileTap={{ scale: 0.985 }}
              disabled={isPending}
              onClick={() => handlePreset(preset)}
              className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/80 px-3 py-2 text-left text-xs font-medium text-slate-200 transition hover:border-[#FF9900]/60 hover:bg-slate-900 disabled:opacity-50"
            >
              <span>{preset.label}</span>
              <span className="font-mono text-[11px] text-[#FF9900]">{preset.command}</span>
            </motion.button>
          ))}
        </div>
      </div>

      {/* Tactile Nokia / JioPhone Handset Chassis */}
      <div className="mx-auto w-full max-w-[350px] rounded-[2.2rem] border-2 border-slate-700/80 bg-gradient-to-b from-slate-800 via-slate-900 to-slate-950 p-4 shadow-[0_25px_60px_-15px_rgba(0,0,0,0.85)]">
        {/* Earpiece Speaker Grille */}
        <div className="mb-3 flex flex-col items-center gap-1">
          <div className="h-1.5 w-14 rounded-full bg-slate-700/90 shadow-inner" />
          <span className="font-mono text-[10px] tracking-[0.22em] text-slate-400 uppercase">
            BharatOS • 2G GSM
          </span>
        </div>

        {/* Backlit Monochrome LCD Display */}
        <div className="relative overflow-hidden rounded-xl border-4 border-slate-950 bg-[#9ab082] p-2.5 text-slate-950 shadow-inner lcd-scanlines">
          {/* LCD Top Status Bar */}
          <div className="mb-1.5 flex items-center justify-between border-b border-slate-900/20 pb-1 font-mono text-[10px] font-bold">
            <div className="flex items-center gap-1.5">
              <Signal className="h-3 w-3" />
              <span>2G GSM</span>
              <span className="inline-flex items-center gap-0.5 rounded bg-slate-900/15 px-1 py-0.2">
                <WifiOff className="h-2.5 w-2.5" />
                NO DATA
              </span>
            </div>
            <div className="flex items-center gap-1">
              <span>₹0</span>
              <BatteryCharging className="h-3.5 w-3.5" />
            </div>
          </div>

          {/* LCD Screen Content */}
          <div className="h-[175px] overflow-y-auto pr-1 font-lcd">
            <AnimatePresence mode="wait">
              {isRinging ? (
                <motion.div
                  key="ringing"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  className="flex h-full flex-col items-center justify-center text-center"
                >
                  <motion.div
                    animate={{ scale: [1, 1.15, 1] }}
                    transition={{ repeat: Infinity, duration: 0.6 }}
                  >
                    <PhoneCall className="mb-2 h-8 w-8 text-slate-900" />
                  </motion.div>
                  <p className="text-lg font-bold leading-tight">DIALING +91-1800-MCC...</p>
                  <p className="text-sm opacity-80">1-RING HANGUP (₹0.00 AIRTIME)</p>
                </motion.div>
              ) : inbox.length === 0 ? (
                <motion.div
                  key="empty"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="flex h-full flex-col justify-between py-1"
                >
                  <div>
                    <p className="text-base font-bold leading-tight">MISSEDCALL CLOUD OS v1.0</p>
                    <p className="mt-1 text-sm leading-snug">
                      Zero-Data SMS Inbox Ready. Press 1-Click Preset, Give Missed Call, or SMS:
                    </p>
                    <p className="mt-1 text-sm font-bold">
                      *1 MANDI | *2 RAIL | *3 WATER
                    </p>
                  </div>
                  <p className="text-xs opacity-75">ap-south-1 Mumbai Serverless</p>
                </motion.div>
              ) : (
                <motion.div key="inbox" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-2">
                  {inbox.slice(0, 3).map((msg) => (
                    <div
                      key={msg.id}
                      className="rounded border border-slate-900/25 bg-[#8ca374]/60 p-1.5"
                    >
                      <div className="flex items-center justify-between text-xs font-bold opacity-80">
                        <span>{msg.channel === "MISSED_CALL" ? "📞 MISSED CALL" : `✉ ${msg.query}`}</span>
                        <span>{msg.meta}</span>
                      </div>
                      <p className="mt-0.5 text-[16px] font-bold leading-tight text-slate-950">
                        {msg.reply}
                      </p>
                    </div>
                  ))}
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          {latestTrace && (
            <div className="mt-1 flex items-center justify-between border-t border-slate-900/20 pt-1 font-mono text-[9px] font-semibold">
              <span>{latestTrace.encoding} • {latestTrace.units}/{latestTrace.encoding === "GSM-7" ? 160 : 70}</span>
              <span>{latestTrace.segments} SEG • {latestTrace.latency_ms}ms</span>
            </div>
          )}
        </div>

        {/* Missed Call + Custom SMS Bar */}
        <div className="mt-3 space-y-2">
          <Button
            variant="emerald"
            size="lg"
            disabled={isPending}
            onClick={() =>
              void onTrigger({
                text: smsText || "KANDA LASALGAON",
                channel: "MISSED_CALL",
                lang: resolvedLang,
                simulateRupeeTrap,
              })
            }
            className="w-full"
          >
            <PhoneCall className="h-4 w-4" />
            {isRinging ? "1-Ring Hangup..." : "Give Missed Call (₹0)"}
          </Button>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              void onTrigger({
                text: smsText,
                channel: "SMS",
                lang: resolvedLang,
                simulateRupeeTrap,
              });
            }}
            className="flex gap-1.5"
          >
            <input
              type="text"
              value={smsText}
              onChange={(e) => setSmsText(e.target.value)}
              placeholder="Type SMS: KANDA, RAIL, PANI, ASK..."
              className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 font-mono text-xs text-slate-100 placeholder:text-slate-500 focus:border-[#FF9900] focus:outline-none"
            />
            <Button type="submit" size="sm" disabled={isPending}>
              <Send className="h-3.5 w-3.5" />
            </Button>
          </form>
        </div>

        {/* Tactile T9 Keypad */}
        <div className="mt-3 grid grid-cols-3 gap-1.5">
          {T9_KEYS.map((key) => (
            <motion.button
              key={key.num}
              whileTap={{ scale: 0.93, y: 1 }}
              type="button"
              onClick={() => handleKeyPress(key.num)}
              className="flex flex-col items-center justify-center rounded-lg border border-slate-700/80 bg-slate-800/80 py-1.5 text-slate-100 shadow-sm transition hover:border-slate-500 hover:bg-slate-700/80"
            >
              <span className="font-mono text-sm font-bold leading-none">{key.num}</span>
              <span className="mt-0.5 font-mono text-[8px] tracking-wider text-slate-400">
                {key.sub}
              </span>
            </motion.button>
          ))}
        </div>

        {/* Language & ₹-Trap Guard Toggles */}
        <div className="mt-3 space-y-2 rounded-xl border border-slate-800 bg-slate-950/70 p-2.5">
          <div className="flex items-center justify-between text-xs">
            <div className="flex items-center gap-1.5 text-slate-300">
              <Languages className="h-3.5 w-3.5 text-[#FF9900]" />
              <span>{devanagari ? "Devanagari UCS-2 (70c)" : "Romanized GSM-7 (160c)"}</span>
            </div>
            <Switch checked={devanagari} onCheckedChange={setDevanagari} />
          </div>
          <div className="flex items-center justify-between text-xs">
            <div className="flex items-center gap-1.5 text-slate-300">
              <ShieldAlert className={cn("h-3.5 w-3.5", simulateRupeeTrap ? "text-rose-400" : "text-emerald-400")} />
              <span>Test ₹-Trap Guard</span>
            </div>
            <Switch checked={simulateRupeeTrap} onCheckedChange={setSimulateRupeeTrap} />
          </div>
        </div>
      </div>
    </div>
  );
}
