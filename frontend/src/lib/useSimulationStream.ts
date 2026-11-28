"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import type {
  ApiError,
  SimulationEvent,
  SimulationStatus,
} from "../types/domain";
import {
  API_BASE,
  ApiRequestError,
  getSimulation,
  isSimulationEvent,
  type SimulationRecord,
} from "./api";

const TERMINAL = new Set<SimulationStatus>(["COMPLETED", "FAILED", "CANCELLED"]);
const EVENT_TYPES = [
  "STATUS_CHANGED",
  "AGENT_COMPLETED",
  "COMPLETED",
  "FAILED",
  "HEARTBEAT",
] as const;

export interface AgentProgress {
  status: "running" | "done" | "failed";
  latencyMs?: number;
}

export interface SimulationStreamState {
  status: SimulationStatus | null;
  progress: number;
  agents: Record<string, AgentProgress>;
  events: SimulationEvent[];
  error: ApiError | null;
  isConnected: boolean;
  simulation: SimulationRecord | null;
}

const EMPTY_STATE: SimulationStreamState = {
  status: null,
  progress: 0,
  agents: {},
  events: [],
  error: null,
  isConnected: false,
  simulation: null,
};

function toApiError(error: unknown): ApiError {
  if (error instanceof ApiRequestError) {
    return {
      schema_version: "1.0",
      code: error.code,
      message: error.message,
      details: error.details,
      request_id: error.requestId,
      retryable: error.retryable,
    };
  }
  return {
    schema_version: "1.0",
    code: "INTERNAL_ERROR",
    message: "A conexão com a simulação caiu. Tente novamente.",
    details: null,
    request_id: "",
    retryable: true,
  };
}

function progressFor(status: SimulationStatus): number {
  if (status === "CREATED") return 0;
  if (status === "ANONYMIZING") return 10;
  if (status === "SIMULATING_PARALLEL") return 30;
  if (status === "JUDGING_CONSTRAINTS") return 70;
  return 100;
}

export function useSimulationStream(simulationId: string | null) {
  const [state, setState] = useState<SimulationStreamState>(EMPTY_STATE);
  const [attempt, setAttempt] = useState(0);
  const seen = useRef(new Set<string>());

  const reconnect = useCallback(() => {
    setAttempt((value) => value + 1);
  }, []);

  useEffect(() => {
    if (!simulationId) {
      setState(EMPTY_STATE);
      return;
    }

    let disposed = false;
    let failures = 0;
    const sourceRef: { current: EventSource | null } = { current: null };
    seen.current = new Set();
    setState(EMPTY_STATE);

    const close = () => {
      sourceRef.current?.close();
      sourceRef.current = null;
    };

    const fallback = async () => {
      try {
        const simulation = await getSimulation(simulationId);
        if (disposed) return;
        setState((previous) => {
          const agents: Record<string, AgentProgress> = {
            ...previous.agents,
          };
          for (const agent of simulation.failed_agents) {
            agents[agent] = { status: "failed" };
          }
          for (const [key, progress] of Object.entries(previous.agents)) {
            agents[key] = progress;
          }
          return {
            ...previous,
            status: simulation.status,
            progress:
              previous.progress || progressFor(simulation.status),
            agents,
            isConnected: false,
            simulation,
            error: simulation.error
              ? {
                  schema_version: "1.0",
                  code: simulation.error.code,
                  message: simulation.error.message,
                  details: null,
                  request_id: "",
                  retryable: simulation.error.retryable ?? true,
                }
              : previous.error,
          };
        });
      } catch (error) {
        if (!disposed) {
          setState((previous) => ({
            ...previous,
            isConnected: false,
            error: toApiError(error),
          }));
        }
      }
    };

    const ingest = (event: MessageEvent<string>) => {
      let parsed: unknown;
      try {
        parsed = JSON.parse(event.data);
      } catch {
        return;
      }
      if (!isSimulationEvent(parsed)) return;
      if (seen.current.has(parsed.event_id)) return;
      seen.current.add(parsed.event_id);

      const terminal =
        TERMINAL.has(parsed.status) ||
        parsed.type === "COMPLETED" ||
        parsed.type === "FAILED";

      setState((previous) => {
        const agents = { ...previous.agents };
        if (parsed.type === "AGENT_COMPLETED" && parsed.agent) {
          const latency = parsed.payload.latency_ms;
          agents[parsed.agent] = {
            status: "done",
            latencyMs: typeof latency === "number" ? latency : undefined,
          };
        }
        return {
          ...previous,
          status: parsed.status,
          progress: Math.max(previous.progress, parsed.progress_pct),
          agents,
          events: [...previous.events, parsed],
          isConnected: terminal ? false : previous.isConnected,
          error:
            parsed.type === "FAILED"
              ? {
                  schema_version: "1.0",
                  code: String(parsed.payload.code ?? "LLM_UNAVAILABLE"),
                  message: parsed.message,
                  details: null,
                  request_id: "",
                  retryable: true,
                }
              : previous.error,
        };
      });

      if (terminal) {
        close();
        if (parsed.status === "COMPLETED") void fallback();
      }
    };

    const connect = () => {
      const source = new EventSource(
        `${API_BASE}/api/simulations/${encodeURIComponent(simulationId)}/events`,
      );
      sourceRef.current = source;
      source.onopen = () => {
        failures = 0;
        if (!disposed) {
          setState((previous) => ({
            ...previous,
            isConnected: true,
            error: null,
          }));
        }
      };
      for (const type of EVENT_TYPES) {
        source.addEventListener(type, ingest as EventListener);
      }
      source.onerror = () => {
        if (disposed) return;
        failures += 1;
        setState((previous) => ({ ...previous, isConnected: false }));
        if (failures >= 3) {
          close();
          void fallback();
        }
      };
    };

    connect();

    return () => {
      disposed = true;
      close();
    };
  }, [simulationId, attempt]);

  return { state, reconnect };
}
