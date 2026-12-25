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
      <span>We build the websites and</span> <span>systems your business runs on,</span> <span>and the AI that takes the</span>{" "}
      <span>repetitive work off your team.</span>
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
          New websites, booking and payment systems, client portals, and the email and admin in between. Based in
          Auckland, working across New Zealand.
        </p>
      </div>
    </Section>
  );
}
