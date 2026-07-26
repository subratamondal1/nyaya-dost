"use client";

import { useRef, useState } from "react";
import { useCanUseLiveCamera } from "@/shared/hooks/useCanUseLiveCamera";
import { CameraCapture } from "@/shared/ui/CameraCapture";
import { CameraIcon, MicIcon } from "@/shared/ui/icons";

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
          className="action-card action-card-primary"
          onClick={onStart}
        >
          <span className="action-card-icon">
            <MicIcon className="icon-sm" />
          </span>
          <span>
            <span className="action-card-title">बोलिए</span>
            <span className="action-card-hint">
              Tap and speak your question
            </span>
          </span>
        </button>
        <button
          type="button"
          className="action-card action-card-secondary"
          onClick={handlePhotoClick}
        >
          <span className="action-card-icon">
            <CameraIcon className="icon-sm" />
          </span>
          <span>
            <span className="action-card-title">फ़ोटो लें</span>
            <span className="action-card-hint">Photograph the notice</span>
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
