type ChooseScreenProps = {
  readonly onContinue: () => void;
  readonly onRestart: () => void;
};

export function ChooseScreen({
  onContinue,
  onRestart,
}: ChooseScreenProps): React.JSX.Element {
  return (
    <section className="screen">
      <p className="eyebrow">You are not alone</p>
      <h2>What would you like to do?</h2>
      <p className="copy">
        Ask a follow-up and Nyaya-Dost will keep the context of this
        conversation.
      </p>
      <button type="button" className="primary" onClick={onContinue}>
        Ask another question
      </button>
      <button type="button" className="secondary" onClick={onRestart}>
        Start over
      </button>
    </section>
  );
}
