import { Composition } from 'remotion';
import { Reel, FPS, DURATION_S } from './Reel';
import { DuoFold, DuoUnfold, DuoFoldStill, FOLD_FPS, FOLD_FRAMES } from './DuoFold';
import { ReelV4, DURATION_S as DURATION_V4 } from './ReelV4';

export const Root = () => (
  <>
  <Composition
    id="DuoReel"
    component={Reel}
    durationInFrames={Math.round(DURATION_S * FPS)}
    fps={FPS}
    width={1080}
    height={1920}
  />
  <Composition id="DuoReelV4" component={ReelV4} durationInFrames={Math.round(DURATION_V4 * FPS)} fps={FPS} width={1080} height={1920} />
  <Composition id="DuoFold" component={DuoFold} durationInFrames={FOLD_FRAMES} fps={FOLD_FPS} width={1080} height={1920} />
  <Composition id="DuoUnfold" component={DuoUnfold} durationInFrames={FOLD_FRAMES} fps={FOLD_FPS} width={1080} height={1920} />
  <Composition id="DuoFoldStill" component={DuoFoldStill} durationInFrames={1} fps={FOLD_FPS} width={1080} height={1920} defaultProps={{ angle: 0, hand: 1, centred: 0 }} />
  </>
);
