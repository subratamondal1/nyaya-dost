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
  const label: string = isRecording ? "Tap to finish" : "Tap to speak";
  return (
    <section className="screen">
      <p className="eyebrow">Speak naturally</p>
      <h2>What happened?</h2>
      <p className="copy">
        Tell me what the lender said, or ask the legal question worrying you.
      </p>
      <button
        type="button"
        className={`record-button ${isRecording ? "recording" : ""}`}
        onClick={onRecord}
        aria-pressed={isRecording}
      >
        {label}
      </button>
      <p className="status">
        {isRecording
          ? "Listening… tap the red button when you are done."
          : "Your recording stays on this phone until you send it."}
      </p>
      {error ? (
        <p className="error" role="alert">
          {error}
        </p>
      ) : null}
    </section>
  );
}
