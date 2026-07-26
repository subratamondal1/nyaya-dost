"use client";

import { useCallback, useRef, useState } from "react";

type RecorderState = "idle" | "recording" | "error";

export type Recorder = {
  readonly state: RecorderState;
  readonly error: string | null;
  readonly start: () => Promise<void>;
  readonly stop: () => Promise<Blob>;
};

export function useRecorder(): Recorder {
  const [state, setState] = useState<RecorderState>("idle");
  const [error, setError] = useState<string | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const streamRef = useRef<MediaStream | null>(null);

  const start = useCallback(async (): Promise<void> => {
    try {
      const stream: MediaStream = await navigator.mediaDevices.getUserMedia({
        audio: true,
      });
      const recorder: MediaRecorder = new MediaRecorder(stream);
      chunksRef.current = [];
      recorder.ondataavailable = (event: BlobEvent): void => {
        if (event.data.size > 0) chunksRef.current.push(event.data);
      };
      recorderRef.current = recorder;
      streamRef.current = stream;
      recorder.start();
      setError(null);
      setState("recording");
    } catch {
      setError("Microphone access is needed to ask your question.");
      setState("error");
    }
  }, []);

  const stop = useCallback(async (): Promise<Blob> => {
    const recorder: MediaRecorder | null = recorderRef.current;
    if (recorder?.state !== "recording")
      throw new Error("No active recording.");

    const recording: Blob = await new Promise<Blob>(
      (resolve: (value: Blob) => void): void => {
        recorder.onstop = (): void => {
          const audio: Blob = new Blob(chunksRef.current, {
            type: recorder.mimeType || "audio/webm",
          });
          resolve(audio);
        };
        recorder.stop();
      },
    );
    streamRef.current?.getTracks().forEach((track: MediaStreamTrack): void => {
      track.stop();
    });
    recorderRef.current = null;
    streamRef.current = null;
    setState("idle");
    return recording;
  }, []);

  return { state, error, start, stop };
}
