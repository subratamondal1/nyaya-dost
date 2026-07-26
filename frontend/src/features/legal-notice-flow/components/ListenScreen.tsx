"use client";

import { useRef, useState } from "react";
import { useCanUseLiveCamera } from "@/shared/hooks/useCanUseLiveCamera";
import { CameraCapture } from "@/shared/ui/CameraCapture";
import { CameraIcon, MicIcon, StopIcon, UploadIcon } from "@/shared/ui/icons";
import { Orb } from "@/shared/ui/Orb";

type ListenScreenProps = {
  readonly isRecording: boolean;
  readonly error: string | null;
  readonly onRecord: () => void;
  readonly onCameraCapture: (image: Blob) => void;
  readonly onFileUpload: (image: Blob) => void;
};

export function ListenScreen({
  isRecording,
  error,
  onRecord,
  onCameraCapture,
  onFileUpload,
}: ListenScreenProps): React.JSX.Element {
  const canUseLiveCamera = useCanUseLiveCamera();
  const [cameraOpen, setCameraOpen] = useState<boolean>(false);
  const cameraInputRef = useRef<HTMLInputElement>(null);
  const uploadInputRef = useRef<HTMLInputElement>(null);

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
      <div className="listen-center">
        {isRecording ? (
          <>
            <Orb />
            <p className="listen-status">सुन रहा हूँ…</p>
          </>
        ) : (
          <p className="listen-status">रिकॉर्ड बटन दबाएँ और अपना सवाल बोलें</p>
        )}
        <p className="recording-privacy">
          रिकॉर्डिंग भेजने से पहले आपके फोन पर रहती है
        </p>
      </div>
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
