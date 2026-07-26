"use client";

import { useEffect, useState } from "react";
import { toAudioUrl } from "@/shared/lib/api-client";
import { ArriveScreen } from "./components/ArriveScreen";
import { ChooseScreen } from "./components/ChooseScreen";
import { KnowScreen } from "./components/KnowScreen";
import { ListenScreen } from "./components/ListenScreen";
import { ThinkScreen } from "./components/ThinkScreen";
import { useAnalyzePipeline } from "./hooks/useAnalyzePipeline";
import { useRecorder } from "./hooks/useRecorder";
import type { FlowStage } from "./types";

const sessionStorageKey: string = "legalfriend-session-id";

function getSessionId(): string {
  const existing: string | null = localStorage.getItem(sessionStorageKey);
  if (existing) return existing;
  const created: string = crypto.randomUUID();
  localStorage.setItem(sessionStorageKey, created);
  return created;
}

export function LegalNoticeFlow(): React.JSX.Element {
  const [stage, setStage] = useState<FlowStage>("arrive");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const recorder = useRecorder();
  const pipeline = useAnalyzePipeline();

  useEffect((): void => setSessionId(getSessionId()), []);

  useEffect((): undefined | (() => void) => {
    if (!pipeline.result) return undefined;
    const nextAudioUrl: string = toAudioUrl(
      pipeline.result.advice.audio_payload_b64,
    );
    setAudioUrl(nextAudioUrl);
    return (): void => URL.revokeObjectURL(nextAudioUrl);
  }, [pipeline.result]);

  useEffect((): void => {
    if (pipeline.isLoading) setStage("think");
    if (pipeline.result) setStage("know");
    if (pipeline.error) setStage("listen");
  }, [pipeline.error, pipeline.isLoading, pipeline.result]);

  const handleRecord = async (): Promise<void> => {
    if (recorder.state !== "recording") {
      await recorder.start();
      return;
    }
    const audio: Blob = await recorder.stop();
    if (sessionId) await pipeline.submit(audio, sessionId);
  };

  const restart = (): void => {
    const nextSessionId: string = crypto.randomUUID();
    localStorage.setItem(sessionStorageKey, nextSessionId);
    setSessionId(nextSessionId);
    setAudioUrl(null);
    setStage("arrive");
  };

  return (
    <main className="flow">
      <header className="chrome">
        <span className="brand">Nyaya-Dost</span>
        <span className="eyebrow">Legal first response</span>
      </header>
      {stage === "arrive" ? (
        <ArriveScreen onStart={(): void => setStage("listen")} />
      ) : null}
      {stage === "listen" ? (
        <ListenScreen
          isRecording={recorder.state === "recording"}
          error={recorder.error ?? pipeline.error}
          onRecord={(): void => void handleRecord()}
        />
      ) : null}
      {stage === "think" ? <ThinkScreen status={pipeline.status} /> : null}
      {stage === "know" && pipeline.result ? (
        <KnowScreen
          result={pipeline.result}
          audioUrl={audioUrl}
          onContinue={(): void => setStage("choose")}
          onRestart={restart}
        />
      ) : null}
      {stage === "choose" ? (
        <ChooseScreen
          onContinue={(): void => setStage("listen")}
          onRestart={restart}
        />
      ) : null}
    </main>
  );
}
