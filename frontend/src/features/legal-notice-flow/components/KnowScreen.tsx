import { useEffect, useRef } from "react";

import type { ConversationTurn } from "@/features/legal-notice-flow/types";

type KnowScreenProps = {
  readonly turns: readonly ConversationTurn[];
  readonly onContinue: () => void;
  readonly onRestart: () => void;
};

export function KnowScreen({
  turns,
  onContinue,
  onRestart,
}: KnowScreenProps): React.JSX.Element {
  const latestTurnRef = useRef<HTMLDivElement>(null);

  useEffect((): void => {
    latestTurnRef.current?.scrollIntoView({
      behavior: "smooth",
      block: "start",
    });
  }, []);

  return (
    <section className="screen conversation-screen">
      <p className="eyebrow">What the law says</p>
      <div className="conversation-transcript">
        {turns.map(
          (turn: ConversationTurn, index: number): React.JSX.Element => {
            const captionsUrl: string = `data:text/vtt,${encodeURIComponent(
              `WEBVTT\n\n00:00.000 --> 99:59.000\n${turn.result.advice.transcript}`,
            )}`;
            const isLatest: boolean = index === turns.length - 1;
            return (
              <div
                className="conversation-turn"
                key={turn.id}
                ref={isLatest ? latestTurnRef : undefined}
              >
                <p className="transcript user-turn">
                  {turn.result.advice.verbatim_transcript}
                </p>
                <article className="notice">
                  <p>{turn.result.summary_card}</p>
                </article>
                <p className="transcript">{turn.result.advice.transcript}</p>
                {turn.audioUrl ? (
                  <audio
                    className="audio"
                    controls
                    autoPlay={isLatest}
                    src={turn.audioUrl}
                  >
                    <track
                      kind="captions"
                      src={captionsUrl}
                      srcLang={turn.result.advice.language}
                      label="Reply transcript"
                      default
                    />
                    Your browser cannot play this reply.
                  </audio>
                ) : null}
                <div className="citations">
                  {turn.result.citations.map(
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
              </div>
            );
          },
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
