"use client";

import { useEffect, useRef, useState } from "react";
import type {
  AnalyzeResponse,
  Citation,
} from "@/features/legal-notice-flow/schemas/analyze.schema";
import type { ConversationTurn } from "@/features/legal-notice-flow/types";
import { useCanUseLiveCamera } from "@/shared/hooks/useCanUseLiveCamera";
import { CameraCapture } from "@/shared/ui/CameraCapture";
import {
  CameraIcon,
  MicIcon,
  PlusIcon,
  SpeakerIcon,
  StopIcon,
  UploadIcon,
} from "@/shared/ui/icons";
import { Orb } from "@/shared/ui/Orb";

type ConversationScreenProps = {
  readonly turns: readonly ConversationTurn[];
  readonly isRecording: boolean;
  readonly isThinking: boolean;
  readonly thinkingStatus: string;
  readonly error: string | null;
  readonly onRecord: () => void;
  readonly onCameraCapture: (image: Blob) => void;
  readonly onFileUpload: (image: Blob) => void;
  readonly onRestart: () => void;
};

function splitHeadline(text: string): { headline: string; body: string } {
  const match = text.match(/^(.*?[.!?।])(\s|$)/);
  if (!match) return { headline: text, body: "" };
  return { headline: match[1], body: text.slice(match[0].length).trim() };
}

function VerdictCard({
  turn,
  autoPlay,
}: {
  readonly turn: ConversationTurn;
  readonly autoPlay: boolean;
}): React.JSX.Element {
  const audioRef = useRef<HTMLAudioElement>(null);
  const [isPlaying, setIsPlaying] = useState<boolean>(false);
  const result: AnalyzeResponse = turn.result;
  const { headline, body } = splitHeadline(result.advice.transcript);
  const topCitation: Citation | undefined = result.citations[0];

  useEffect((): void => {
    if (autoPlay) {
      audioRef.current?.play().catch((): void => undefined);
      setIsPlaying(true);
    }
  }, [autoPlay]);

  function togglePlayback(): void {
    const audio: HTMLAudioElement | null = audioRef.current;
    if (!audio) return;
    if (audio.paused) {
      audio.play().catch((): void => undefined);
      setIsPlaying(true);
    } else {
      audio.pause();
      setIsPlaying(false);
    }
  }

  return (
    <div className="conversation-turn">
      <p className="transcript user-turn">
        {result.advice.verbatim_transcript}
      </p>
      <article className="verdict-card">
        <div className="verdict-headline-row">
          <h2 className="verdict-headline">{headline}</h2>
          {turn.audioUrl ? (
            <button
              type="button"
              className="replay-control"
              onClick={togglePlayback}
              aria-label={
                isPlaying ? "Pause reply audio" : "Replay reply audio"
              }
            >
              <SpeakerIcon className="icon-sm" />
            </button>
          ) : null}
        </div>
        {body ? <p className="verdict-body">{body}</p> : null}
        {topCitation ? (
          <p className="verdict-citation">{topCitation.citation_string}</p>
        ) : null}
        {turn.audioUrl ? (
          <audio
            ref={audioRef}
            className="hidden"
            src={turn.audioUrl}
            onEnded={(): void => setIsPlaying(false)}
          >
            <track kind="captions" default label="Reply transcript" />
          </audio>
        ) : null}
        {result.citations.length > 1 ? (
          <details className="verdict-more-citations">
            <summary>Full citations ({result.citations.length})</summary>
            <div className="citations">
              {result.citations.map(
                (citation: Citation): React.JSX.Element => (
                  <article
                    className="citation"
                    key={`${citation.citation_string}-${citation.score}`}
                  >
                    <strong>{citation.citation_string}</strong>
                    <span>{citation.content}</span>
                  </article>
                ),
              )}
            </div>
          </details>
        ) : null}
      </article>
    </div>
  );
}

export function ConversationScreen({
  turns,
  isRecording,
  isThinking,
  thinkingStatus,
  error,
  onRecord,
  onCameraCapture,
  onFileUpload,
  onRestart,
}: ConversationScreenProps): React.JSX.Element {
  const canUseLiveCamera = useCanUseLiveCamera();
  const [cameraOpen, setCameraOpen] = useState<boolean>(false);
  const cameraInputRef = useRef<HTMLInputElement>(null);
  const uploadInputRef = useRef<HTMLInputElement>(null);
  const latestTurnRef = useRef<HTMLDivElement>(null);
  const voiceModeActive: boolean = isRecording || isThinking;

  useEffect((): void => {
    if (!voiceModeActive) {
      latestTurnRef.current?.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });
    }
  }, [voiceModeActive]);

  function handleCameraClick(): void {
    if (canUseLiveCamera) {
      setCameraOpen(true);
    } else {
      cameraInputRef.current?.click();
    }
  }

  function handleCameraChange(
    event: React.ChangeEvent<HTMLInputElement>,
  ): void {
    const file: File | undefined = event.target.files?.[0];
    if (file) onCameraCapture(file);
  }

  function handleLiveCapture(image: Blob): void {
    setCameraOpen(false);
    onCameraCapture(image);
  }

  function handleUploadChange(
    event: React.ChangeEvent<HTMLInputElement>,
  ): void {
    const file: File | undefined = event.target.files?.[0];
    if (file) onFileUpload(file);
  }

  return (
    <section className="listen-screen">
      <p className="connection-status">CONNECTED</p>

      {voiceModeActive ? (
        <div className="listen-center">
          <Orb size={isThinking ? 140 : 220} speed={isThinking ? 1.8 : 1} />
          <p className="listen-status">
            {isRecording ? "सुन रहा हूँ…" : "जाँच हो रही है…"}
          </p>
          {isThinking ? (
            <p className="think-substatus">{thinkingStatus}</p>
          ) : null}
        </div>
      ) : (
        <div className="conversation-transcript">
          {turns.length === 0 ? (
            <p className="listen-status">रिकॉर्ड बटन दबाएँ और अपना सवाल बोलें</p>
          ) : (
            turns.map(
              (turn: ConversationTurn, index: number): React.JSX.Element => {
                const isLatest: boolean = index === turns.length - 1;
                return (
                  <div key={turn.id} ref={isLatest ? latestTurnRef : undefined}>
                    <VerdictCard turn={turn} autoPlay={isLatest} />
                  </div>
                );
              },
            )
          )}
        </div>
      )}

      {error ? (
        <p className="error" role="alert">
          {error}
        </p>
      ) : null}

      <div className="listen-controls">
        <button
          type="button"
          className="camera-control"
          onClick={handleCameraClick}
          aria-label="Photograph the notice"
        >
          <CameraIcon className="icon-sm" />
        </button>
        <button
          type="button"
          className={`listen-record-control ${isRecording ? "recording" : ""}`}
          onClick={onRecord}
          aria-label={
            isRecording ? "Stop recording and send" : "Start recording"
          }
          aria-pressed={isRecording}
        >
          {isRecording ? (
            <StopIcon className="icon-sm" />
          ) : (
            <MicIcon className="icon-sm" />
          )}
        </button>
        <button
          type="button"
          className="upload-control"
          onClick={(): void => uploadInputRef.current?.click()}
          aria-label="Upload a photo"
        >
          <UploadIcon className="icon-sm" />
        </button>
        <button
          type="button"
          className="upload-control"
          onClick={onRestart}
          aria-label="Start a new conversation"
        >
          <PlusIcon className="icon-sm" />
        </button>
      </div>
      <div className="recording-progress" />

      <input
        ref={cameraInputRef}
        type="file"
        accept="image/*"
        capture="environment"
        onChange={handleCameraChange}
        className="hidden"
      />
      <input
        ref={uploadInputRef}
        type="file"
        accept="image/*"
        onChange={handleUploadChange}
        className="hidden"
      />

      <CameraCapture
        open={cameraOpen}
        onCapture={handleLiveCapture}
        onClose={(): void => setCameraOpen(false)}
      />
    </section>
  );
}
