"use client";

import { useRef, useState } from "react";
import { useCanUseLiveCamera } from "@/shared/hooks/useCanUseLiveCamera";
import { CameraCapture } from "@/shared/ui/CameraCapture";

type ArriveScreenProps = {
  readonly onStart: () => void;
  readonly onPhotoCaptured: (image: Blob) => void;
};

export function ArriveScreen({
  onStart,
  onPhotoCaptured,
}: ArriveScreenProps): React.JSX.Element {
  const cameraInputRef = useRef<HTMLInputElement>(null);
  const canUseLiveCamera = useCanUseLiveCamera();
  const [cameraOpen, setCameraOpen] = useState<boolean>(false);

  function handlePhotoClick(): void {
    if (canUseLiveCamera) {
      setCameraOpen(true);
    } else {
      cameraInputRef.current?.click();
    }
  }

  function handleFileChange(event: React.ChangeEvent<HTMLInputElement>): void {
    const file: File | undefined = event.target.files?.[0];
    if (file) onPhotoCaptured(file);
  }

  function handleLiveCapture(image: Blob): void {
    setCameraOpen(false);
    onPhotoCaptured(image);
  }

  return (
    <section className="arrive-screen">
      <div className="arrive-intro">
        <p className="arrive-wordmark">न्याय-दोस्त</p>
        <p className="arrive-tagline">अपना कानूनी हक़, अपनी भाषा में सुनिए</p>
      </div>
      <div className="arrive-actions">
        <button
          type="button"
          className="pill-button pill-primary"
          onClick={onStart}
        >
          <span aria-hidden="true">◉</span>
          <span>बोलिए</span>
        </button>
        <button
          type="button"
          className="pill-button pill-secondary"
          onClick={handlePhotoClick}
        >
          <span aria-hidden="true">□</span>
          <span>
            फ़ोटो लें
            <small>Photograph the notice</small>
          </span>
        </button>
      </div>

      <input
        ref={cameraInputRef}
        type="file"
        accept="image/*"
        capture="environment"
        onChange={handleFileChange}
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
