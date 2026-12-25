"use client";

import { useSyncExternalStore, type CSSProperties, type FormEvent } from "react";
import { jumpToAudit } from "@/lib/scroll";
import { onYours, setSite, yours } from "@/lib/yours";

/**
 * The last window on the pile is empty, and it is the reader's: its address bar
 * takes their website. The same address stands beside "Let's talk." and in the
 * audit form (lib/yours.ts), so it is typed once.
 */
export function NextWindow({ i }: { i: number }) {
  const site = useSyncExternalStore(
    onYours,
    () => yours.site,
    () => ""
  );
  const go = (e: FormEvent) => {
    e.preventDefault();
    jumpToAudit();
  };
  return (
    <article className="ww-win ww-next" style={{ "--i": i } as CSSProperties}>
      <form className="ww-in" onSubmit={go} noValidate>
        <div className="ww-bar">
          <span className="ww-dots" aria-hidden />
          <input
            className="ww-address"
            aria-label="Your website"
            value={site}
            placeholder="yourbusiness.co.nz"
            inputMode="url"
            autoComplete="url"
            autoCapitalize="none"
            autoCorrect="off"
            spellCheck={false}
            enterKeyHint="go"
            onChange={(e) => setSite(e.currentTarget.value)}
          />
        </div>
        <div className="ww-empty">
          <h3 className="ww-yours">
            The next one
            <br />
            is yours.
          </h3>
          <div className="ww-ask">
            <p>Type your address in the bar above. We’ll look at what you have now and tell you what we would change, free.</p>
            <button type="submit" className="pill btn-shine pill-lg">
              <span>Get my free audit</span>
              <span className="pill-arrow" aria-hidden>
                <span>→</span>
                <span>→</span>
              </span>
            </button>
          </div>
        </div>
      </form>
    </article>
  );
}
