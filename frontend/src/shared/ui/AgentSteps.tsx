"use client";

import { useEffect, useRef, useState } from "react";

type StepStatus = "idle" | "running" | "done";

type StepDef = {
  readonly id: string;
  readonly label: string;
  readonly detail: string;
};

const STEPS: readonly StepDef[] = [
  {
    id: "intent",
    label: "Intent Agent",
    detail: "Classifying what kind of question this is",
  },
  {
    id: "facts",
    label: "Facts Agent",
    detail: "Extracting lender, amount, threat type",
  },
  {
    id: "retrieval",
    label: "Retrieval",
    detail: "Searching the statutory corpus",
  },
  {
    id: "advocate",
    label: "Advocate Agent",
    detail: "Drafting a grounded answer",
  },
  {
    id: "critic",
    label: "Critic Agent",
    detail: "Checking the draft against the excerpts",
  },
  {
    id: "judge",
    label: "Judge Agent",
    detail: "Finalizing the answer and citations",
  },
];

const STEP_INTERVAL_MS = 2200;

type AgentStepsProps = {
  readonly active: boolean;
};

export function AgentSteps({
  active,
}: AgentStepsProps): React.JSX.Element | null {
  const [stepIndex, setStepIndex] = useState<number>(0);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect((): (() => void) | undefined => {
    if (!active) {
      if (intervalRef.current) clearInterval(intervalRef.current);
      return undefined;
    }
    setStepIndex(0);
    intervalRef.current = setInterval((): void => {
      setStepIndex((current: number): number =>
        Math.min(current + 1, STEPS.length - 1),
      );
    }, STEP_INTERVAL_MS);
    return (): void => {
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [active]);

  if (!active) return null;

  const completed: number = stepIndex;

  return (
    <div className="agent-steps lf-border-beam" data-beam="on">
      <div className="agent-steps-header">
        <span className="agent-steps-title">Agent Pipeline</span>
        <span className="agent-steps-meta">
          {completed} of {STEPS.length}
        </span>
      </div>
      {STEPS.map((step: StepDef, index: number): React.JSX.Element => {
        const status: StepStatus =
          index < stepIndex ? "done" : index === stepIndex ? "running" : "idle";
        return (
          <div className="agent-step-row" key={step.id}>
            <span className="agent-step-icon">
              {status === "done" ? (
                <span className="agent-step-icon-done">✓</span>
              ) : status === "running" ? (
                <span className="agent-step-icon-running" />
              ) : (
                <span className="agent-step-icon-idle" />
              )}
            </span>
            <span className="agent-step-label">
              {step.label}
              <span className="agent-step-detail">{step.detail}</span>
            </span>
            <span
              className={`agent-step-status ${status === "running" ? "running" : ""}`}
            >
              {status === "idle"
                ? "Queued"
                : status === "running"
                  ? "Running"
                  : "Done"}
            </span>
          </div>
        );
      })}
    </div>
  );
}
