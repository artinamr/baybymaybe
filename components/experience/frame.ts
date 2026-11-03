/**
 * R3F's frame driver, handed to the one loop (Experience) by the stage's lazy
 * chunk when it loads (./stage.tsx). Until then there is no canvas and nothing
 * to advance. Kept out of the page's first bundle: importing `advance` from
 * @react-three/fiber there pulled three.js and R3F (the largest file of the
 * page) into the scripts the page has to download before it can hydrate.
 */
export const frame: { advance: ((seconds: number) => void) | null } = { advance: null };
