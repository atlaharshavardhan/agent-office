import { bundle } from "@remotion/bundler";
import { renderMedia, renderStill, selectComposition } from "@remotion/renderer";
import path from "path";
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts") });
const opts = { browserExecutable: "/opt/pw-browsers/chromium_headless_shell", chromiumOptions: { gl: "swangle" } };
const composition = await selectComposition({ serveUrl, id: "FsdView", ...opts });
if (process.argv[2] === "still") {
  for (const f of [0, 48, 95]) await renderStill({ composition, serveUrl, output: `out/still_${f}.png`, frame: f, ...opts });
} else {
  await renderMedia({ composition, serveUrl, codec: "h264", crf: 16, outputLocation: path.resolve("out/fsd_view.mp4"), onProgress: ({progress}) => { if (Math.round(progress*100) % 25 === 0) console.log("p", progress.toFixed(2)); }, ...opts });
}
console.log("done");
