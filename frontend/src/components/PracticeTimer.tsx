import { useEffect, useState } from "react";

/** A start/stop timer; reports the start time and whole minutes (at least 1) when stopped. */
export function PracticeTimer({ onStop }: { onStop: (startedAt: Date, minutes: number) => void }) {
  const [started, setStarted] = useState<Date | null>(null);
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    if (!started) return undefined;
    const timer = window.setInterval(
      () => setSeconds(Math.floor((Date.now() - started.getTime()) / 1000)),
      1000,
    );
    return () => window.clearInterval(timer);
  }, [started]);
  const clock = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
  return (
    <div className="toolbar" aria-label="Practice timer">
      <span className="timer" aria-live="off">
        {clock}
      </span>
      {started ? (
        <button
          type="button"
          onClick={() => {
            const elapsed = (Date.now() - started.getTime()) / 60000;
            onStop(started, Math.max(1, Math.round(elapsed)));
            setStarted(null);
            setSeconds(0);
          }}
        >
          Stop
        </button>
      ) : (
        <button type="button" onClick={() => setStarted(new Date())}>
          Start timer
        </button>
      )}
    </div>
  );
}
