"use client";

import { useCallback, useEffect, useState } from "react";

import type { AnalyzeResponse } from "@/features/legal-notice-flow/schemas/analyze.schema";
import { ApiError, analyzeAudio } from "@/shared/lib/api-client";

type PipelineState = {
  readonly isLoading: boolean;
  readonly status: string;
  readonly result: AnalyzeResponse | null;
  readonly error: string | null;
};

export type AnalyzePipeline = PipelineState & {
  readonly submit: (audio: Blob, sessionId: string) => Promise<void>;
};

const loadingStatuses: readonly string[] = [
  "Listening to your question…",
  "Checking the applicable law…",
  "Preparing a clear answer…",
];

export function useAnalyzePipeline(): AnalyzePipeline {
  const [state, setState] = useState<PipelineState>({
    isLoading: false,
    status: loadingStatuses[0],
    result: null,
    error: null,
  });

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

  const submit = useCallback(
    async (audio: Blob, sessionId: string): Promise<void> => {
      setState({
        isLoading: true,
        status: loadingStatuses[0],
        result: null,
        error: null,
      });
      try {
        const result: AnalyzeResponse = await analyzeAudio(audio, sessionId);
        setState({
          isLoading: false,
          status: loadingStatuses[0],
          result,
          error: null,
        });
      } catch (error: unknown) {
        const message: string =
          error instanceof ApiError
            ? error.userMessage
            : "Something went wrong. Please try again.";
        setState({
          isLoading: false,
          status: loadingStatuses[0],
          result: null,
          error: message,
        });
      }
    },
    [],
  );

  return { ...state, submit };
}
