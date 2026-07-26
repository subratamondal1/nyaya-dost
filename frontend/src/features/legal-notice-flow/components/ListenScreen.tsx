import { Orb } from "@/shared/ui/Orb";

type ListenScreenProps = {
  readonly isRecording: boolean;
  readonly error: string | null;
  readonly onRecord: () => void;
};

export function ListenScreen({
  isRecording,
  error,
  onRecord,
}: ListenScreenProps): React.JSX.Element {
  return (
    <section className="listen-screen">
      <p className="connection-status">CONNECTED</p>
      <div className="listen-center">
        <Orb />
        <p className="listen-status">
          {isRecording ? "सुन रहा हूँ…" : "बोलने के लिए लाल बटन दबाएँ"}
        </p>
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
          disabled
          aria-label="Photograph the notice"
        >
          □
        </button>
        <button
          type="button"
          className={`listen-record-control ${isRecording ? "recording" : ""}`}
          onClick={onRecord}
          aria-label={isRecording ? "Stop recording" : "Start recording"}
          aria-pressed={isRecording}
        >
          <span />
        </button>
        <span className="control-spacer" />
      </div>
      <div className="recording-progress" />
    </section>
  );
}
