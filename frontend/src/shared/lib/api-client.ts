import { siteConfig } from "@/config/site";
import {
  type AnalyzeResponse,
  analyzeResponseSchema,
  apiErrorSchema,
} from "@/features/legal-notice-flow/schemas/analyze.schema";

export class ApiError extends Error {
  public constructor(public readonly userMessage: string) {
    super(userMessage);
  }
}

export async function analyzeAudio(
  audio: Blob,
  sessionId: string,
): Promise<AnalyzeResponse> {
  const formData: FormData = new FormData();
  formData.append("audio", audio, "question.webm");

  const response: Response = await fetch(
    `${siteConfig.apiBaseUrl}/api/v1/analyze`,
    {
      method: "POST",
      headers: { "X-Session-Id": sessionId },
      body: formData,
    },
  );

  const payload: unknown = await response.json().catch((): null => null);
  if (!response.ok) {
    const errorResult = apiErrorSchema.safeParse(payload);
    throw new ApiError(
      errorResult.success
        ? errorResult.data.error.message_user
        : "Something went wrong. Please try again.",
    );
  }

  return analyzeResponseSchema.parse(payload);
}

export function toAudioUrl(audioPayloadB64: string): string {
  const decoded: string = atob(audioPayloadB64);
  const buffer: ArrayBuffer = new ArrayBuffer(decoded.length);
  const bytes: Uint8Array = new Uint8Array(buffer);
  for (let index: number = 0; index < decoded.length; index += 1) {
    bytes[index] = decoded.charCodeAt(index);
  }
  const blob: Blob = new Blob([buffer], { type: "audio/wav" });
  return URL.createObjectURL(blob);
}
