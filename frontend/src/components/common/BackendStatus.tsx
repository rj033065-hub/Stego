"use client";

import { useCallback, useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { checkHealth } from "@/lib/api";
import { BackendConnectionState, HealthResponse } from "@/types";

export function BackendStatus() {
  const [state, setState] = useState<BackendConnectionState>("checking");
  const [healthData, setHealthData] = useState<HealthResponse | null>(null);
  const [isRefreshing, setIsRefreshing] = useState(false);

  const verifyHealth = useCallback(async () => {
    setIsRefreshing(true);
    try {
      const data = await checkHealth();
      setHealthData(data);
      setState("connected");
    } catch {
      setHealthData(null);
      setState("disconnected");
    } finally {
      setIsRefreshing(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    checkHealth()
      .then((data) => {
        if (active) {
          setHealthData(data);
          setState("connected");
        }
      })
      .catch(() => {
        if (active) {
          setHealthData(null);
          setState("disconnected");
        }
      });

    const interval = window.setInterval(verifyHealth, 30000);
    return () => {
      active = false;
      window.clearInterval(interval);
    };
  }, [verifyHealth]);

  return (
    <div aria-live="polite" className={`flex items-center gap-2 rounded border px-2.5 py-2 text-[10px] sm:px-3 ${
      state === "connected" ? "border-[#354331] bg-[#141a12] text-[#b3c79f]" :
      state === "disconnected" ? "border-[#49312e] bg-[#1c1312] text-[#d7a29a]" :
      "border-[#343434] bg-[#141414] text-[#a1a1aa]"
    }`}>
      <span className={`h-1.5 w-1.5 rounded-full ${
        state === "connected" ? "bg-[#8ba779]" : state === "disconnected" ? "bg-[#ba6f62]" : "bg-[#898990]"
      }`} />
      <span className="hidden sm:inline">{state === "checking" ? "Connecting" : state === "connected" ? `API online · v${healthData?.version}` : "API offline"}</span>
      <button
        type="button"
        onClick={verifyHealth}
        disabled={isRefreshing}
        aria-label="Refresh backend status"
        title="Refresh backend status"
        className="rounded p-0.5 text-current opacity-70 transition-opacity hover:opacity-100 disabled:opacity-40"
      >
        <RefreshCw className={`h-3 w-3 ${isRefreshing ? "animate-spin" : ""}`} />
      </button>
    </div>
  );
}
