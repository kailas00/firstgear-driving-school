import type { Scenario } from "@/driveiq/data/scenarios";
import { useEffect, useRef } from "react";
import { createGame } from "@/driveiq/phaser/DriveIQGame";
import type { Bridge } from "@/driveiq/phaser/events";

export default function PhaserCanvas({ bridge, scenario }: { bridge: Bridge; scenario: Scenario }) {
  const host = useRef<HTMLDivElement>(null);
  useEffect(() => {
    // Strict Mode cleans up the first effect before the next frame.
    let game: ReturnType<typeof createGame> | undefined;
    const syncVisibility = () => {
      if (document.hidden) game?.pause();
      else game?.resume();
    };
    document.addEventListener("visibilitychange", syncVisibility);
    const frame = requestAnimationFrame(() => {
      if (host.current) game = createGame(host.current, bridge, scenario.id);
      syncVisibility();
    });
    return () => {
      document.removeEventListener("visibilitychange", syncVisibility);
      cancelAnimationFrame(frame);
      game?.destroy(true);
    };
  }, [bridge, scenario]);

  return <div ref={host} className="viewport" role="img" aria-label={scenario.title} />;
}
