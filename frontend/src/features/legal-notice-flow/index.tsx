"use client";

import { useEffect, useState } from "react";
import { BackIcon } from "@/shared/ui/icons";
import { ThemeToggle } from "@/shared/ui/ThemeToggle";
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
  const [, setDocumentImage] = useState<Blob | null>(null);
  const recorder = useRecorder();
  const pipeline = useAnalyzePipeline();

  useEffect((): void => setSessionId(getSessionId()), []);

  useEffect((): void => {
    if (pipeline.isLoading) setStage("think");
    if (pipeline.turns.length > 0 && !pipeline.isLoading) setStage("know");
    if (pipeline.error) setStage("listen");
  }, [pipeline.error, pipeline.isLoading, pipeline.turns.length]);

  const handleRecord = async (): Promise<void> => {
    if (recorder.state !== "recording") {
      await recorder.start();
      return;
    }
    const audio: Blob = await recorder.stop();
    if (sessionId) await pipeline.submit(audio, sessionId);
  };

  const startVoice = async (): Promise<void> => {
    setStage("listen");
    await recorder.start();
  };

  const handlePhotoCaptured = async (image: Blob): Promise<void> => {
    setDocumentImage(image);
    setStage("listen");
    await recorder.start();
  };

  const restart = (): void => {
    const nextSessionId: string = crypto.randomUUID();
    localStorage.setItem(sessionStorageKey, nextSessionId);
    setSessionId(nextSessionId);
    setDocumentImage(null);
    pipeline.reset();
    setStage("arrive");
  };

  return (
    <main className="flow">
      {stage !== "arrive" ? (
        <button
          type="button"
          className="chrome-back"
          onClick={(): void => setStage("arrive")}
          aria-label="Back to start"
        >
          <BackIcon className="icon-sm" />
        </button>
      ) : null}
      <div className="chrome-right">
        <ThemeToggle />
      </div>

      {stage === "arrive" ? (
        <ArriveScreen
          onStart={(): void => void startVoice()}
          onPhotoCaptured={(image: Blob): void =>
            void handlePhotoCaptured(image)
          }
        />
      ) : null}
      {stage === "listen" ? (
        <ListenScreen
          isRecording={recorder.state === "recording"}
          error={recorder.error ?? pipeline.error}
          onRecord={(): void => void handleRecord()}
          onCameraCapture={(image: Blob): void => setDocumentImage(image)}
          onFileUpload={(image: Blob): void => setDocumentImage(image)}
        />
      ) : null}
      {stage === "think" ? <ThinkScreen status={pipeline.status} /> : null}
      {stage === "know" && pipeline.turns.length > 0 ? (
        <KnowScreen
          turns={pipeline.turns}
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
