import { bundle } from "@remotion/bundler";
import { renderMedia, renderStill, selectComposition } from "@remotion/renderer";
import path from "path";
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts") });
const opts = { browserExecutable: "/opt/pw-browsers/chromium_headless_shell" };
const composition = await selectComposition({ serveUrl, id: process.env.COMP || "TeslaWhoop", ...opts });
if (process.argv[2] === "still") {
  const fr = process.argv.slice(3).map(Number);
  for (const f of fr) await renderStill({ composition, serveUrl, output: path.resolve(`out/${process.env.COMP || "TeslaWhoop"}_${f}.png`), frame: f, ...opts });
} else {
  let last = -1;
  await renderMedia({ composition, serveUrl, codec: "h264", crf: 16, concurrency: 4, outputLocation: path.resolve(process.env.FR ? `out/${process.env.COMP}_part.mp4` : `out/${process.env.COMP || "TeslaWhoop"}_silent.mp4`), ...(process.env.FR ? { frameRange: process.env.FR.split("-").map(Number) } : {}),
    onProgress: ({ progress }) => { const p = Math.floor(progress * 10); if (p !== last) { last = p; console.log("p", progress.toFixed(2)); } }, ...opts });
}
console.log("done");
