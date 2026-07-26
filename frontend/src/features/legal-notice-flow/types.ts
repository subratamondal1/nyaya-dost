export type FlowStage = "arrive" | "listen" | "think" | "know" | "choose";

export type Language = "en-IN" | "hi-IN";

export type ConversationTurn = {
  readonly userText: string;
  readonly replyText: string;
};
