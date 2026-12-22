import type { CSSProperties } from "react";
import { Section, Marker } from "./Section";

/**
 * 01 · THE STUDIO — the thesis, read through the stone. The statement is set
 * twice: the ink original, and an exact paper-coloured duplicate clipped to the
 * stone's projected silhouette (lib/project.ts), so letters flip from ink to
 * paper precisely where the black stone passes behind them. No blend modes.
 */
function Line({ inverted = false }: { inverted?: boolean }) {
  return (
    <p className={`statement ${inverted ? "is-inverted" : ""}`} aria-hidden={inverted || undefined}>
      We build the websites and systems your business runs on, and the <span className="accent">AI</span> that takes the
      repetitive work off your team.
    </p>
  );
}

export function Statement() {
  return (
    <Section id="statement" labelledBy="statement-title">
      <div className="statement-sec">
        <Marker of="statement">
          <span id="statement-title">The studio</span>
        </Marker>
        <div className="statement-wrap rv-wipe">
          <Line />
          <div className="inversion" data-inversion aria-hidden>
            <Line inverted />
          </div>
        </div>
        <p className="statement-body rv-fade" style={{ "--i": 3 } as CSSProperties}>
          Strategy, design, engineering and aftercare sit with the same people, so nothing is lost in a hand-off and you
          always know who to call.
        </p>
      </div>
    </Section>
  );
}
