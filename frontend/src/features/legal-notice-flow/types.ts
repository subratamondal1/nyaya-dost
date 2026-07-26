import type { AnalyzeResponse } from "@/features/legal-notice-flow/schemas/analyze.schema";

export type FlowStage = "arrive" | "listen" | "think" | "know" | "choose";

export type Language = "en-IN" | "hi-IN";

export type ConversationTurn = {
  readonly id: string;
  readonly result: AnalyzeResponse;
  readonly audioUrl: string | null;
};
