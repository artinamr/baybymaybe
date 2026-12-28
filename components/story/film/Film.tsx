"use client";

import { useEffect, useRef } from "react";
import { run } from "./run";

/** THE FILM's place on the page. Loaded on /story/ only, behind the door (run.ts does everything). */
export default function Film() {
  const stage = useRef<HTMLDivElement>(null);
  useEffect(() => run(stage.current!), []);
  return <div className="st-film" ref={stage} />;
}
