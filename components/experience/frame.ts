/**
 * The hand-off from the stage's lazy chunk (./stage.tsx) to the page: R3F's
 * frame driver for the one loop (Experience), and a signal that the stage's
 * downloads are done (the page's pictures wait for it, so they never share
 * the network with the scripts the loader waits for). Until the stage has
 * loaded there is no canvas and nothing to advance.
 *
 * Kept out of the page's first bundle: importing `advance` from
 * @react-three/fiber there pulled three.js and R3F (the largest file of the
 * page) into the scripts the page had to download before it could hydrate.
 */
type Advance = (seconds: number) => void;

const waiting = new Set<() => void>();

export const frame = {
  /** R3F's `advance`, once the stage's chunks have loaded (null before). */
  advance: null as Advance | null,
  /** Called once by ./stage.tsx, as the stage's chunks load. */
  arrive(advance: Advance) {
    frame.advance = advance;
    waiting.forEach((fn) => fn());
    waiting.clear();
  },
  /** Runs `fn` once the stage's chunks have loaded (now, if they have). Returns an unsubscribe. */
  whenLoaded(fn: () => void): () => void {
    if (frame.advance) {
      fn();
      return () => {};
    }
    waiting.add(fn);
    return () => {
      waiting.delete(fn);
    };
  },
};
