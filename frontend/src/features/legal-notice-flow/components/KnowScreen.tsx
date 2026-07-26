import type { AnalyzeResponse } from "@/features/legal-notice-flow/schemas/analyze.schema";

type KnowScreenProps = {
  readonly result: AnalyzeResponse;
  readonly audioUrl: string | null;
  readonly onContinue: () => void;
  readonly onRestart: () => void;
};

export function KnowScreen({
  result,
  audioUrl,
  onContinue,
  onRestart,
}: KnowScreenProps): React.JSX.Element {
  const captionsUrl: string = `data:text/vtt,${encodeURIComponent(`WEBVTT\n\n00:00.000 --> 99:59.000\n${result.advice.transcript}`)}`;
  return (
    <section className="screen">
      <p className="eyebrow">What the law says</p>
      <h2>Here is your next step.</h2>
      <article className="notice">
        <p>{result.summary_card}</p>
      </article>
      <p className="transcript">{result.advice.transcript}</p>
      {audioUrl ? (
        <audio className="audio" controls autoPlay src={audioUrl}>
          <track
            kind="captions"
            src={captionsUrl}
            srcLang={result.advice.language}
            label="Reply transcript"
            default
          />
          Your browser cannot play this reply.
        </audio>
      ) : null}
      <div className="citations">
        {result.citations.map(
          (citation): React.JSX.Element => (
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
      <button type="button" className="primary" onClick={onContinue}>
        Ask a follow-up
      </button>
      <button type="button" className="secondary" onClick={onRestart}>
        Start a new conversation
      </button>
    </section>
  );
}
