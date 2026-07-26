"use client";

import { useEffect, useState } from "react";
import { BackIcon, PlusIcon } from "@/shared/ui/icons";
import { ThemeToggle } from "@/shared/ui/ThemeToggle";
import { ArriveScreen } from "./components/ArriveScreen";
import { ConversationScreen } from "./components/ConversationScreen";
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

  const handleRecord = async (): Promise<void> => {
    if (recorder.state !== "recording") {
      await recorder.start();
      return;
    }
    const audio: Blob = await recorder.stop();
    if (sessionId) await pipeline.submit(audio, sessionId);
  };

  const startVoice = async (): Promise<void> => {
    setStage("conversation");
    await recorder.start();
  };

  const handlePhotoCaptured = async (image: Blob): Promise<void> => {
    setDocumentImage(image);
    setStage("conversation");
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
        {stage === "conversation" && pipeline.turns.length > 0 ? (
          <button
            type="button"
            className="chrome-globe"
            onClick={restart}
            aria-label="Start a new conversation"
          >
            <PlusIcon className="icon-sm" />
          </button>
        ) : null}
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
      {stage === "conversation" ? (
        <ConversationScreen
          turns={pipeline.turns}
          isRecording={recorder.state === "recording"}
          isThinking={pipeline.isLoading}
          thinkingStatus={pipeline.status}
          error={recorder.error ?? pipeline.error}
          onRecord={(): void => void handleRecord()}
          onCameraCapture={(image: Blob): void => setDocumentImage(image)}
          onFileUpload={(image: Blob): void => setDocumentImage(image)}
        />
      ) : null}
    </main>
  );
}
