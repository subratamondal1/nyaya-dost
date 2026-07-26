type ArriveScreenProps = { readonly onStart: () => void };

export function ArriveScreen({
  onStart,
}: ArriveScreenProps): React.JSX.Element {
  return (
    <section className="screen">
      <p className="eyebrow">Your calm legal first response</p>
      <h1>Know where you stand.</h1>
      <p className="copy">
        Ask a question in your own words. Nyaya-Dost listens, checks the law,
        and gives you a clear next step.
      </p>
      <button type="button" className="primary" onClick={onStart}>
        Ask by voice
      </button>
    </section>
  );
}
