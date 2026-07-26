type ArriveScreenProps = { readonly onStart: () => void };

export function ArriveScreen({
  onStart,
}: ArriveScreenProps): React.JSX.Element {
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
        <button type="button" className="pill-button pill-secondary" disabled>
          <span aria-hidden="true">□</span>
          <span>
            फ़ोटो लें
            <small>Photograph the notice</small>
          </span>
        </button>
      </div>
    </section>
  );
}
