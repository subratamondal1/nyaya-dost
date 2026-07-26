import { useEffect, useRef, useState } from "react";

import type {
  AnalyzeResponse,
  Citation,
} from "@/features/legal-notice-flow/schemas/analyze.schema";
import type { ConversationTurn } from "@/features/legal-notice-flow/types";

type KnowScreenProps = {
  readonly turns: readonly ConversationTurn[];
  readonly onContinue: () => void;
  readonly onRestart: () => void;
};

function splitHeadline(summary: string): { headline: string; body: string } {
  const match = summary.match(/^(.*?[.!?])(\s|$)/);
  if (!match) return { headline: summary, body: "" };
  return { headline: match[1], body: summary.slice(match[0].length).trim() };
}

function VerdictCard({
  turn,
  autoPlay,
}: {
  readonly turn: ConversationTurn;
  readonly autoPlay: boolean;
}): React.JSX.Element {
  const audioRef = useRef<HTMLAudioElement>(null);
  const [isPlaying, setIsPlaying] = useState<boolean>(false);
  const result: AnalyzeResponse = turn.result;
  const { headline, body } = splitHeadline(result.summary_card);
  const topCitation: Citation | undefined = result.citations[0];

  useEffect((): void => {
    if (autoPlay) {
      audioRef.current?.play().catch((): void => undefined);
      setIsPlaying(true);
    }
  }, [autoPlay]);

  function togglePlayback(): void {
    const audio: HTMLAudioElement | null = audioRef.current;
    if (!audio) return;
    if (audio.paused) {
      audio.play().catch((): void => undefined);
      setIsPlaying(true);
    } else {
      audio.pause();
      setIsPlaying(false);
    }
  }

  return (
    <div className="conversation-turn">
      <p className="transcript user-turn">
        {turn.result.advice.verbatim_transcript}
      </p>
      <article className="verdict-card">
        <h2 className="verdict-headline">{headline}</h2>
        {body ? <p className="verdict-body">{body}</p> : null}
        {topCitation ? (
          <p className="verdict-citation">{topCitation.citation_string}</p>
        ) : null}
        {turn.audioUrl ? (
          <>
            <button
              type="button"
              className="pill-button pill-primary verdict-listen"
              onClick={togglePlayback}
            >
              <span aria-hidden="true">{isPlaying ? "❚❚" : "🔊"}</span>
              <span>सुनें</span>
            </button>
            <audio
              ref={audioRef}
              className="hidden"
              src={turn.audioUrl}
              onEnded={(): void => setIsPlaying(false)}
            >
              <track kind="captions" default label="Reply transcript" />
            </audio>
          </>
        ) : null}
        {result.citations.length > 1 ? (
          <details className="verdict-more-citations">
            <summary>Full citations ({result.citations.length})</summary>
            <div className="citations">
              {result.citations.map(
                (citation: Citation): React.JSX.Element => (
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
          </details>
        ) : null}
      </article>
    </div>
  );
}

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
      <div className="conversation-transcript">
        {turns.map(
          (turn: ConversationTurn, index: number): React.JSX.Element => {
            const isLatest: boolean = index === turns.length - 1;
            return (
              <div key={turn.id} ref={isLatest ? latestTurnRef : undefined}>
                <VerdictCard turn={turn} autoPlay={isLatest} />
              </div>
            );
          },
        )}
      </div>
      <button
        type="button"
        className="pill-button pill-secondary"
        onClick={onContinue}
      >
        <span>फिर पूछें</span>
      </button>
      <button type="button" className="secondary" onClick={onRestart}>
        Start a new conversation
      </button>
    </section>
  );
}
