"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import type { ConversationTurn } from "@/features/legal-notice-flow/types";
import { ApiError, analyzeAudio, toAudioUrl } from "@/shared/lib/api-client";

type PipelineState = {
  readonly isLoading: boolean;
  readonly status: string;
  readonly turns: readonly ConversationTurn[];
  readonly error: string | null;
};

export type AnalyzePipeline = PipelineState & {
  readonly submit: (audio: Blob, sessionId: string) => Promise<void>;
  readonly reset: () => void;
  readonly clearError: () => void;
};

const loadingStatuses: readonly string[] = [
  "Listening to your question…",
  "Checking the applicable law…",
  "Preparing a clear answer…",
];

const initialState: PipelineState = {
  isLoading: false,
  status: loadingStatuses[0],
  turns: [],
  error: null,
};

export function useAnalyzePipeline(): AnalyzePipeline {
  const [state, setState] = useState<PipelineState>(initialState);
  const abortRef = useRef<AbortController | null>(null);

  useEffect((): (() => void) | undefined => {
    if (!state.isLoading) return undefined;
    let index: number = 0;
    const intervalId: ReturnType<typeof setInterval> = setInterval((): void => {
      index = (index + 1) % loadingStatuses.length;
      setState(
        (current: PipelineState): PipelineState => ({
          ...current,
          status: loadingStatuses[index],
        }),
      );
    }, 1300);
    return (): void => clearInterval(intervalId);
  }, [state.isLoading]);

  useEffect((): (() => void) => {
    return (): void => abortRef.current?.abort();
  }, []);

  const submit = useCallback(
    async (audio: Blob, sessionId: string): Promise<void> => {
      abortRef.current?.abort();
      const controller: AbortController = new AbortController();
      abortRef.current = controller;

      setState(
        (current: PipelineState): PipelineState => ({
          ...current,
          isLoading: true,
          status: loadingStatuses[0],
          error: null,
        }),
      );
      try {
        const result = await analyzeAudio(audio, sessionId, controller.signal);
        const turn: ConversationTurn = {
          id: crypto.randomUUID(),
          result,
          audioUrl: toAudioUrl(result.advice.audio_payload_b64),
        };
        setState(
          (current: PipelineState): PipelineState => ({
            isLoading: false,
            status: loadingStatuses[0],
            turns: [...current.turns, turn],
            error: null,
          }),
        );
      } catch (error: unknown) {
        if (error instanceof DOMException && error.name === "AbortError")
          return;
        const message: string =
          error instanceof ApiError
            ? error.userMessage
            : "Something went wrong. Please try again.";
        setState(
          (current: PipelineState): PipelineState => ({
            ...current,
            isLoading: false,
            status: loadingStatuses[0],
            error: message,
          }),
        );
      }
    },
    [],
  );

  const reset = useCallback((): void => {
    abortRef.current?.abort();
    for (const turn of state.turns) {
      if (turn.audioUrl) URL.revokeObjectURL(turn.audioUrl);
    }
    setState(initialState);
  }, [state.turns]);

  const clearError = useCallback((): void => {
    setState(
      (current: PipelineState): PipelineState => ({ ...current, error: null }),
    );
  }, []);

  return { ...state, submit, reset, clearError };
}
