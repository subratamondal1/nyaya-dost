"use client";

import type { Citation as CitationSource } from "@/features/legal-notice-flow/schemas/analyze.schema";
import { resolveSourceUrl } from "@/shared/lib/citationSources";

export function Citation({
  index,
  source,
}: {
  readonly index: number;
  readonly source: CitationSource | undefined;
}): React.JSX.Element {
  if (!source) return <sup className="citation-marker">[{index}]</sup>;

  const url: string | null = resolveSourceUrl(source.citation_string);

  return (
    <a
      href={url ?? undefined}
      target={url ? "_blank" : undefined}
      rel={url ? "noreferrer" : undefined}
      className="citation-marker"
      title={source.citation_string}
      aria-label={`Citation ${index} — ${source.citation_string}`}
      onClick={(event: React.MouseEvent): void => {
        if (!url) event.preventDefault();
      }}
    >
      [{index}]
    </a>
  );
}
