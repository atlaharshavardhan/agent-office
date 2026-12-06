import React from "react";
import { Composition } from "remotion";
import { FsdView } from "./FsdView";
import { FsdView2 } from "./FsdView2";
import { XrayCar } from "./XrayCar";
import { TeslaWhoop } from "./TeslaWhoop";
import { TeslaV3 } from "./TeslaV3";
import { TeslaV2 } from "./TeslaV2";
export const Root: React.FC = () => (
  <>
    <Composition id="FsdView" component={FsdView} durationInFrames={96} fps={24} width={1272} height={768} />
    <Composition id="XrayCar" component={XrayCar} durationInFrames={1} fps={30} width={600} height={1200} />
    <Composition id="FsdView2" component={FsdView2} durationInFrames={170} fps={30} width={1520} height={932} />
    <Composition id="TeslaWhoop" component={TeslaWhoop} durationInFrames={1350} fps={30} width={1080} height={1920} />
    <Composition id="TeslaShort-HF-45s" component={TeslaWhoop} durationInFrames={1350} fps={30} width={1080} height={1920} defaultProps={{ base: "base_hf.mp4", aiChip: true }} />
    <Composition id="TeslaShort-HF-42s" component={TeslaV3} durationInFrames={1200} fps={30} width={1080} height={1920} defaultProps={{ base: "base_v3e.mp4", aiChip: true }} />
    <Composition id="TeslaShort-HF-45s-v2" component={TeslaV2} durationInFrames={1350} fps={30} width={1080} height={1920} defaultProps={{ base: "base_v2h.mp4", aiChip: true }} />
  </>
);
