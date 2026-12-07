import { Composition } from 'remotion';
import { Reel, FPS, DURATION_S } from './Reel';
import { DuoFold, DuoUnfold, DuoFoldStill, FOLD_FPS, FOLD_FRAMES } from './DuoFold';
import { DuoClose, DuoOpen, DuoCloseStill, CLOSE_FPS, CLOSE_FRAMES } from './DuoClose';
import { DuoMovie, MOVIE_FPS, MOVIE_FRAMES } from './DuoMovie';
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
  <Composition id="DuoClose" component={DuoClose} durationInFrames={CLOSE_FRAMES} fps={CLOSE_FPS} width={1080} height={1920} />
  <Composition id="DuoOpen" component={DuoOpen} durationInFrames={CLOSE_FRAMES} fps={CLOSE_FPS} width={1080} height={1920} />
  <Composition id="DuoCloseStill" component={DuoCloseStill} durationInFrames={1} fps={CLOSE_FPS} width={1080} height={1920} defaultProps={{ frame: 0 }} />
  <Composition id="DuoMovie" component={DuoMovie} durationInFrames={MOVIE_FRAMES} fps={MOVIE_FPS} width={1080} height={1920} />
  </>
);
