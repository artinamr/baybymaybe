"use client";

import { useEffect, useRef } from "react";
import { run } from "./run";

/** THE FILM's place on the page. Loaded on /story/ only, behind the door (run.ts does everything). */
export default function Film() {
  const stage = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let end: ReturnType<typeof run> = () => {};
    // (It can ask to be made anew.)
    const make = () => {
      end(true);
      end = run(stage.current!, make);
    };
    make();
    return () => end();
  }, []);
  return <div className="st-film" ref={stage} />;
}
