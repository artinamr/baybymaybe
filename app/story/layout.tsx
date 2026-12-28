import type { Viewport } from "next";
import type { ReactNode } from "react";
import "./story.css";

/** (A phone's own bar round the page: as dark as the hall.) */
export const viewport: Viewport = { themeColor: "#050507" };

/** The story loads its own stylesheet (the door, the film's words and controls, the transcript); no other page does. */
export default function StoryLayout({ children }: { children: ReactNode }) {
  return children;
}
