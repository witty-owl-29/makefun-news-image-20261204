// Entry program for the 4 December 2026 news-image bounty (Node 22).
//
// The picture itself is entry.png beside this file. The program checks
// that the file really is a PNG or JPEG inside the gate limits, then
// copies it to the output directory as entry.png. It never deletes the
// output directory; at most it creates it when missing.
//
// Local run:  mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts

import { copyFileSync, mkdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";

const LIMITS = { bytes: 1048576, width: 1024, height: 1024 };
const source = new URL("./entry.png", import.meta.url);
const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
const target = join(outDir, "entry.png");

function pngSize(buf: Buffer): { w: number; h: number } | null {
  const sig = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
  if (buf.length < 24 || !sig.every((v, i) => buf[i] === v)) return null;
  if (buf.toString("ascii", 12, 16) !== "IHDR") return null;
  return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) };
}

function jpegSize(buf: Buffer): { w: number; h: number } | null {
  if (buf.length < 4 || buf[0] !== 0xff || buf[1] !== 0xd8) return null;
  let at = 2;
  while (at + 9 <= buf.length && buf[at] === 0xff) {
    const marker = buf[at + 1]!;
    if (marker >= 0xc0 && marker <= 0xcf && marker !== 0xc4 && marker !== 0xc8 && marker !== 0xcc) {
      return { w: buf.readUInt16BE(at + 7), h: buf.readUInt16BE(at + 5) };
    }
    if (marker === 0xd9 || marker === 0xda) return null;
    at += 2 + buf.readUInt16BE(at + 2);
  }
  return null;
}

const bytes = readFileSync(source);
const size = pngSize(bytes) ?? jpegSize(bytes);
if (size === null) {
  console.error("entry.png is neither PNG nor JPEG; copying anyway, the gate will refuse it");
} else {
  const problems: string[] = [];
  if (bytes.length > LIMITS.bytes) problems.push(`${bytes.length} bytes over ${LIMITS.bytes}`);
  if (size.w > LIMITS.width || size.h > LIMITS.height) {
    problems.push(`${size.w}x${size.h} over ${LIMITS.width}x${LIMITS.height}`);
  }
  if (problems.length > 0) console.error(`gate limits exceeded: ${problems.join("; ")}`);
}

mkdirSync(outDir, { recursive: true });
copyFileSync(source, target);
console.log(`copied entry.png (${statSync(target).size} bytes) to ${target}`);
