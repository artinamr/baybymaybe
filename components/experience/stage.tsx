"use client";

import { advance } from "@react-three/fiber";
import { frame } from "./frame";

/**
 * The 3D stage as Experience loads it: StageCanvas and R3F's `advance` in ONE
 * lazy chunk group (with three.js), so they arrive together and the page's
 * first bundle holds neither. `advance` is handed over as this module loads,
 * before the canvas can mount.
 */
frame.advance = advance;

export { default } from "@/components/stage/StageCanvas";
