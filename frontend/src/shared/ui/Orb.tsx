"use client";

import { useEffect, useRef } from "react";

export function Orb(): React.JSX.Element {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect((): (() => void) => {
    const canvas: HTMLCanvasElement | null = canvasRef.current;
    if (!canvas) return (): void => undefined;
    const context: CanvasRenderingContext2D | null = canvas.getContext("2d");
    if (!context) return (): void => undefined;

    let frameId: number = 0;
    const render = (time: number): void => {
      const size: number = 220;
      const center: number = size / 2;
      const shiftX: number = Math.sin(time / 1200) * 14;
      const shiftY: number = Math.cos(time / 1600) * 14;
      context.clearRect(0, 0, size, size);
      const glow: CanvasGradient = context.createRadialGradient(
        center + shiftX,
        center + shiftY,
        8,
        center,
        center,
        104,
      );
      glow.addColorStop(0, "rgba(255,255,255,.96)");
      glow.addColorStop(0.25, "rgba(150,150,150,.72)");
      glow.addColorStop(0.58, "rgba(72,72,72,.34)");
      glow.addColorStop(1, "rgba(255,255,255,0)");
      context.fillStyle = glow;
      context.beginPath();
      context.arc(center, center, 104, 0, Math.PI * 2);
      context.fill();
      frameId = requestAnimationFrame(render);
    };
    frameId = requestAnimationFrame(render);
    return (): void => cancelAnimationFrame(frameId);
  }, []);

  return (
    <canvas ref={canvasRef} width="220" height="220" aria-label="Processing" />
  );
}
