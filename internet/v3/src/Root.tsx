import { HookFlash, HOOK_FLASH_FRAMES } from './v4/HookFlash';
import { RefBinWall, RefChunky, RefBinTiles, RefEarth, RefShore, BINWALL_FRAMES, SHORENEW_FRAMES } from './v4/RefLooks';
import React from 'react';
import { Composition } from 'remotion';
import { Prototype } from './Prototype';
import { Vert, Horiz } from './v4/frame';
import { Part2V6, PART2V6_FRAMES } from './v4/Part2V6';
import { DogBetter } from './v4/DogBetter';
import { HookGlobeTravel, HOOK_TRAVEL_FRAMES, HOOK_FAST_FRAMES } from './v4/HookTravel';
import { PhotoShatter3D, SHATTER_FRAMES } from './v4/PhotoShatter3D';
import { FiberJourney, FIBER_FRAMES } from './v4/Fiber';
import { FbB2, FbB3, FbB4 } from './v4/FibreHyd';
import { S1Phone, S1_FRAMES, S2Break, S2_FRAMES, S3Bits, S3_FRAMES, S4Dog, S4_FRAMES, S5Lock, S5_FRAMES, S6Lens, S6_FRAMES, S2Bits, S2B_FRAMES } from './v4/StartAnim';
import { PacketsA, PACKETS_A_FRAMES, LabelB, PACKETS_B_FRAMES, PacketsRing, PACKETS_RING_FRAMES, PacketsStory, PACKETS_STORY_FRAMES } from './v4/PacketsAnim';
import { TowerShot, TOWER_SHOT_FRAMES } from './v4/TowerHyd';
import { EndHer, END_FRAMES, NotifHer } from './v4/EndHer';
import { TowerShotHer } from './v4/TowerHyd';
import { TwH2, TwH3, TwH4, TwB1, TwB2, TwB3, TwB4 } from './v4/TowerHyd';
import { EncB0, EncB1, EncB2, EncB3, EncB4, EncB5, EncB6, EncB7 } from './v4/Encrypt';
import { PktZoom, PktB0, PktB1, PktB2, PktB3, PktB4, PktB5 } from './v4/PacketsHyd';
import { PacketBurst, PACKETS_FRAMES } from './v4/Packets';
import { PacketBurst2, PACKETS2_FRAMES } from './v4/Packets2';
import { London as LondonV4, LONDON_FRAMES } from './v4/London';
import { Flight, FLIGHT_FRAMES } from './v4/Flight';
import { Planet, PLANET_FRAMES } from './v4/Planet';
import { SeaCable, SEACABLE_FRAMES, SEACABLE_FAST_FRAMES } from './v4/SeaCable';
import { Shore, SHORE_FRAMES } from './v4/Shore';
import { Arrive, ARRIVE_FRAMES } from './v4/Arrive';
import { ArriveGrid } from './v4/ArriveGrid';
import { CatPhoto } from './v4/CatPhoto';
import { ServerHall, SERVER_FRAMES } from './v4/ServerHall';
import { LayStream, LayFountain, LayCloud } from './v4/PacketsLayouts';
import { DogBetter } from './v4/DogBetter';
import { DogPhotoOld } from './v4/Story';
import { ArriveReal, REAL_FRAMES } from './v4/ArriveReal';
import { ArriveRain, RAIN_FRAMES } from './v4/ArriveRain';
import { Arrive as ArriveHer, ARRIVE_FRAMES as ARRIVE_HER_FRAMES } from './v4/ArriveAnim';
import { Snap, SNAP_FRAMES } from './v4/Snap';
import { MapFlyover } from './v4/MapFlyover';
import { SeabedMs, RepeaterMs, PlanetMs, SeabedFast, SeabedLight, GlobeSat, SeabedLight12, GlobeSatStart, SeabedLight12b, GlobeSatQ, GlobeHook, SeabedLight12c, GlobeRoute, GLOBE_ROUTE_FRAMES, GlobeCut, GLOBE_CUT_FRAMES, TunnelCable, TunnelDive, TUNNEL_FRAMES, GlobeRef, GLOBE_REF_FRAMES } from './v4/Final';
import { HydRoom, HYD_ROOM_FRAMES } from './v4/HydRoom';
import { HydSend, HYD_SEND_FRAMES, LondonRoom, LONDON_ROOM_FRAMES, Notif, NOTIF_FRAMES, FlyGlobe, FLY_GLOBE_FRAMES } from './v4/Story';
import { HookGlobe, HOOK_GLOBE_FRAMES } from './v4/Hook';
import { Routers, ROUTERS_FRAMES } from './v4/Routers';
import { Underground, UNDER_FRAMES } from './v4/Underground';
import { Seabed, SEABED_FRAMES, SeabedRepeater, REPEATER_FRAMES } from './v4/Seabed';
import { Part1Fly, PART1_FLY_FRAMES, ShortFly, FLY_FRAMES, ShortEndA, END_A_FRAMES, ShortEndB, END_B_FRAMES, ShortOverlay, OVERLAY_FRAMES } from './v4/Short';
import { DuskTorch } from './dusk/Dusk';
import { DuskHouses } from './dusk/Houses';
import { NightHook } from './dusk/NightHook';
import { IsoStreet, IsoHook, IsoWire, IsoFull, IsoNet, Concept, IsoMove, IsoDetail, IsoMoveDetail, IsoHookCine, IsoFullCine, IsoHookView, IsoFullHi, IsoFullV3 } from './dusk/IsoStreet';
import { KidSheet } from './dusk/Kid';
import { AdultSheet, DressSheet } from './dusk/Adult';
import { MapConcept } from './dusk/MapConcept';
import { IsoCity } from './dusk/IsoCity';
import { IsoCity2 } from './dusk/IsoCity2';
import { MarkStrip } from './dusk/MarkStrip';
import { WideWrap } from './lib/WideWrap';
import { Pov, PovHi } from './dusk/Pov';
import { FiberCut, RouterCut, Finale } from './dusk/Extras';
import { World, WorldWeb } from './tail/World';
import { SeaA, SeaCut } from './tail/Sea';
import { Packets, London, EndCard } from './tail/Ends';
import { TailFilm, TAIL_FRAMES } from './tail/Tail';

export const Root: React.FC = () => (
  <>
    <Composition id="FiberJourney" component={() => <Horiz><FiberJourney /></Horiz>} durationInFrames={FIBER_FRAMES} fps={30} width={1920} height={1080} />
    <Composition id="Seabed" component={() => <Horiz><Seabed /></Horiz>} durationInFrames={SEABED_FRAMES} fps={30} width={1920} height={1080} />
    <Composition id="SeabedRepeater" component={() => <Horiz><SeabedRepeater /></Horiz>} durationInFrames={REPEATER_FRAMES} fps={30} width={1920} height={1080} />
    <Composition id="PacketBurst" component={() => <Horiz><PacketBurst /></Horiz>} durationInFrames={PACKETS_FRAMES} fps={30} width={1920} height={1080} />
    <Composition id="Underground" component={() => <Horiz><Underground /></Horiz>} durationInFrames={UNDER_FRAMES} fps={30} width={1920} height={1080} />
    <Composition id="Routers" component={() => <Horiz><Routers /></Horiz>} durationInFrames={ROUTERS_FRAMES} fps={30} width={1920} height={1080} />
    <Composition id="Shore" component={() => <Horiz><Shore /></Horiz>} durationInFrames={SHORE_FRAMES} fps={30} width={1920} height={1080} />
    <Composition id="SeaCable" component={() => <Horiz><SeaCable /></Horiz>} durationInFrames={SEACABLE_FRAMES} fps={30} width={1920} height={1080} />
    <Composition id="Planet" component={() => <Horiz><Planet /></Horiz>} durationInFrames={PLANET_FRAMES} fps={30} width={1920} height={1080} />
    <Composition id="Flight" component={() => <Horiz><Flight /></Horiz>} durationInFrames={FLIGHT_FRAMES} fps={30} width={1920} height={1080} />
    <Composition id="LondonV4" component={() => <Horiz><LondonV4 /></Horiz>} durationInFrames={LONDON_FRAMES} fps={30} width={1920} height={1080} />
    <Composition id="SeabedV" component={() => <Vert><Seabed /></Vert>} durationInFrames={SEABED_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="DogPhotoTallV" component={() => <svg width={1080} height={1350} viewBox="0 -24 190 237.5"><DogBetter tall /></svg>} durationInFrames={1} fps={30} width={1080} height={1350} />
    <Composition id="DogPhotoV" component={() => <svg width={1080} height={1080} viewBox="0 0 190 190"><DogBetter /></svg>} durationInFrames={1} fps={30} width={1080} height={1080} />
    <Composition id="RefBinWallV" component={RefBinWall} durationInFrames={BINWALL_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="RefChunkyV" component={RefChunky} durationInFrames={1} fps={30} width={1080} height={1920} />
    <Composition id="RefBinTilesV" component={RefBinTiles} durationInFrames={1} fps={30} width={1080} height={1920} />
    <Composition id="RefEarthV" component={RefEarth} durationInFrames={1} fps={30} width={1080} height={1920} />
    <Composition id="RefShoreV" component={RefShore} durationInFrames={SHORENEW_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="SeaCableFastV" component={() => <Vert><SeaCable fast /></Vert>} durationInFrames={SEACABLE_FAST_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="HookFlashV" component={HookFlash} durationInFrames={HOOK_FLASH_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="HookTravelFastV" component={() => <Vert><HookGlobeTravel fast /></Vert>} durationInFrames={HOOK_FAST_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="HookTravelRestV" component={() => <Vert><HookGlobeTravel rest /></Vert>} durationInFrames={HOOK_TRAVEL_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="PhotoShatterV" component={PhotoShatter3D} durationInFrames={SHATTER_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="HookTravelRefV" component={() => <Vert><HookGlobeTravel refLook /></Vert>} durationInFrames={HOOK_TRAVEL_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="HookTravelV" component={() => <Vert><HookGlobeTravel /></Vert>} durationInFrames={HOOK_TRAVEL_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="Part2V6" component={Part2V6} durationInFrames={PART2V6_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="SeabedBareV" component={() => <Vert><Seabed bare /></Vert>} durationInFrames={SEABED_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="SeabedRepeaterV" component={() => <Vert><SeabedRepeater /></Vert>} durationInFrames={REPEATER_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="PktB0V" component={PktB0} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="PktB1V" component={PktB1} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="PktB2V" component={PktB2} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="PktB3V" component={PktB3} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="FbB2V" component={FbB2} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="FbB3V" component={FbB3} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="FbB4V" component={FbB4} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="S1V" component={S1Phone} durationInFrames={S1_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="S2V" component={S2Break} durationInFrames={S2_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="S3V" component={S3Bits} durationInFrames={S3_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="S4V" component={S4Dog} durationInFrames={S4_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="S5V" component={S5Lock} durationInFrames={S5_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="S6V" component={S6Lens} durationInFrames={S6_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="CatGoldStillV" component={() => <svg width={1080} height={1080} viewBox="0 0 190 190"><CatPhoto gold /></svg>} durationInFrames={1} fps={30} width={1080} height={1080} />
    <Composition id="ArPalcyanV" component={() => <ArriveReal pal="cyan" />} durationInFrames={REAL_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="ArPalvioletV" component={() => <ArriveReal pal="violet" />} durationInFrames={REAL_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="ArPaltealV" component={() => <ArriveReal pal="teal" />} durationInFrames={REAL_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="ArAV" component={() => <ArriveReal pal="teal" cat="gold" />} durationInFrames={REAL_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="ArBV" component={() => <ArriveReal pal="gold" cat="dark" />} durationInFrames={REAL_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="DogBetterV" component={() => <svg width={1080} height={1080} viewBox="0 0 190 190"><DogBetter /></svg>} durationInFrames={1} fps={30} width={1080} height={1080} />
    <Composition id="DogOldV" component={() => <svg width={1080} height={1080} viewBox="0 0 190 190"><DogPhotoOld /></svg>} durationInFrames={1} fps={30} width={1080} height={1080} />
    <Composition id="LayStreamV" component={LayStream} durationInFrames={150} fps={30} width={1080} height={1920} />
    <Composition id="LayFountainV" component={LayFountain} durationInFrames={150} fps={30} width={1080} height={1920} />
    <Composition id="LayCloudV" component={LayCloud} durationInFrames={150} fps={30} width={1080} height={1920} />
    <Composition id="ServerHallV" component={ServerHall} durationInFrames={SERVER_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="CatStillV" component={() => <svg width={1080} height={1080} viewBox="0 0 190 190"><CatPhoto /></svg>} durationInFrames={1} fps={30} width={1080} height={1080} />
    <Composition id="ArriveRealV" component={ArriveReal} durationInFrames={REAL_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="ArriveRV" component={ArriveRain} durationInFrames={RAIN_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="ArriveGV" component={ArriveGrid} durationInFrames={ARRIVE_HER_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="ArriveHV" component={ArriveHer} durationInFrames={ARRIVE_HER_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="S2BV" component={S2Bits} durationInFrames={S2B_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="PktStoryV" component={PacketsStory} durationInFrames={PACKETS_STORY_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="PktRingV" component={PacketsRing} durationInFrames={PACKETS_RING_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="PktAV" component={PacketsA} durationInFrames={PACKETS_A_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="PktLabelBV" component={LabelB} durationInFrames={PACKETS_B_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="TowerShotV" component={() => <Vert><TowerShot /></Vert>} durationInFrames={TOWER_SHOT_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="EndHerV" component={EndHer} durationInFrames={END_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="TowerShotHerV" component={() => <Vert><TowerShotHer /></Vert>} durationInFrames={190} fps={30} width={1080} height={1920} />
    <Composition id="NotifHerV" component={NotifHer} durationInFrames={NOTIF_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="TwH2V" component={() => <Vert><TwH2 /></Vert>} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="TwH3V" component={() => <Vert><TwH3 /></Vert>} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="TwH4V" component={() => <Vert><TwH4 /></Vert>} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="TwB1V" component={() => <Vert><TwB1 /></Vert>} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="TwB2V" component={() => <Vert><TwB2 /></Vert>} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="TwB3V" component={() => <Vert><TwB3 /></Vert>} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="TwB4V" component={() => <Vert><TwB4 /></Vert>} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="EncB0V" component={EncB0} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="PktZoomV" component={PktZoom} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="EncB1V" component={EncB1} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="EncB2V" component={EncB2} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="EncB3V" component={EncB3} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="EncB4V" component={EncB4} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="EncB5V" component={EncB5} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="EncB6V" component={EncB6} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="EncB7V" component={EncB7} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="PktB5V" component={PktB5} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="PktB4V" component={PktB4} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="PacketBurst2V" component={() => <Vert><PacketBurst2 /></Vert>} durationInFrames={PACKETS2_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="PacketBurstV" component={() => <Vert><PacketBurst /></Vert>} durationInFrames={PACKETS_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="UndergroundV" component={() => <Vert><Underground /></Vert>} durationInFrames={UNDER_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="RoutersV" component={() => <Vert><Routers /></Vert>} durationInFrames={ROUTERS_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="ShoreV" component={() => <Vert><Shore /></Vert>} durationInFrames={SHORE_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="SeaCableV" component={() => <Vert><SeaCable /></Vert>} durationInFrames={SEACABLE_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="HookGlobeV" component={() => <Vert><HookGlobe /></Vert>} durationInFrames={HOOK_GLOBE_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="HydSendV" component={HydSend} durationInFrames={HYD_SEND_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="LondonRoomV" component={LondonRoom} durationInFrames={LONDON_ROOM_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="NotifV" component={Notif} durationInFrames={NOTIF_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="FlyGlobeV" component={() => <Vert><FlyGlobe /></Vert>} durationInFrames={FLY_GLOBE_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="HydRoomV" component={HydRoom} durationInFrames={HYD_ROOM_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="GlobeHookV" component={() => <Vert><GlobeHook /></Vert>} durationInFrames={135} fps={30} width={1080} height={1920} />
    <Composition id="TunnelCableV" component={TunnelCable} durationInFrames={TUNNEL_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="TunnelDiveV" component={TunnelDive} durationInFrames={TUNNEL_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="GlobeRefV" component={() => <Vert><GlobeRef /></Vert>} durationInFrames={GLOBE_REF_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="FlyoverHydLonV" component={() => <MapFlyover origin={[78.4867, 17.385]} destination={[-0.1276, 51.5072]} originLabel="Hyderabad" destinationLabel="London" routeColor="#ffe04a" />} durationInFrames={285} fps={30} width={1080} height={1920} />
    <Composition id="GlobeCutSatV" component={() => <Vert><GlobeCut sat /></Vert>} durationInFrames={GLOBE_CUT_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="GlobeCutRealV" component={() => <Vert><GlobeCut real /></Vert>} durationInFrames={GLOBE_CUT_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="GlobeCutV" component={() => <Vert><GlobeCut /></Vert>} durationInFrames={GLOBE_CUT_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="GlobeRouteV" component={() => <Vert><GlobeRoute /></Vert>} durationInFrames={GLOBE_ROUTE_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="GlobeSatQV" component={() => <Vert><GlobeSatQ /></Vert>} durationInFrames={60} fps={30} width={1080} height={1920} />
    <Composition id="SeabedLight12cV" component={SeabedLight12c} durationInFrames={294} fps={30} width={1080} height={1920} />
    <Composition id="GlobeSatStartV" component={() => <Vert><GlobeSatStart /></Vert>} durationInFrames={60} fps={30} width={1080} height={1920} />
    <Composition id="SeabedLight12bV" component={SeabedLight12b} durationInFrames={294} fps={30} width={1080} height={1920} />
    <Composition id="GlobeSatV" component={() => <Vert><GlobeSat /></Vert>} durationInFrames={60} fps={30} width={1080} height={1920} />
    <Composition id="SeabedLight12V" component={SeabedLight12} durationInFrames={294} fps={30} width={1080} height={1920} />
    <Composition id="SeabedLightV" component={() => <SeabedLight />} durationInFrames={294} fps={30} width={1080} height={1920} />
    <Composition id="SeabedFastV" component={SeabedFast} durationInFrames={294} fps={30} width={1080} height={1920} />
    <Composition id="SeabedMsV" component={SeabedMs} durationInFrames={294} fps={30} width={1080} height={1920} />
    <Composition id="RepeaterMsV" component={RepeaterMs} durationInFrames={225} fps={30} width={1080} height={1920} />
    <Composition id="PlanetMsV" component={PlanetMs} durationInFrames={360} fps={30} width={1080} height={1920} />
    <Composition id="SnapV" component={Snap} durationInFrames={SNAP_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="ArriveV" component={Arrive} durationInFrames={ARRIVE_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="PlanetV" component={() => <Vert><Planet /></Vert>} durationInFrames={PLANET_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="FlightV" component={() => <Vert><Flight /></Vert>} durationInFrames={FLIGHT_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="LondonV4V" component={() => <Vert><LondonV4 /></Vert>} durationInFrames={LONDON_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="FiberJourneyV" component={() => <Vert><FiberJourney /></Vert>} durationInFrames={FIBER_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="ShortFly" component={ShortFly} durationInFrames={FLY_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="ShortEndA" component={ShortEndA} durationInFrames={END_A_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="ShortEndB" component={ShortEndB} durationInFrames={END_B_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="ShortOverlay" component={ShortOverlay} durationInFrames={OVERLAY_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="Prototype" component={Prototype} durationInFrames={240} fps={30} width={1080} height={1920} />
    <Composition id="DuskTorch" component={DuskTorch} durationInFrames={150} fps={30} width={1080} height={1920} />
    <Composition id="DuskHouses" component={DuskHouses} durationInFrames={150} fps={30} width={1080} height={1920} />
    <Composition id="NightHook" component={NightHook} durationInFrames={468} fps={30} width={1080} height={1920} />
    <Composition id="IsoStreet" component={IsoStreet} durationInFrames={150} fps={30} width={1080} height={1920} />
    <Composition id="KidSheet" component={KidSheet} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="AdultSheet" component={AdultSheet} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="DressSheet" component={DressSheet} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="IsoHook" component={IsoHook} durationInFrames={468} fps={30} width={1080} height={1920} />
    <Composition id="IsoWire" component={IsoWire} durationInFrames={222} fps={30} width={1080} height={1920} />
    <Composition id="IsoFull" component={IsoFull} durationInFrames={1245} fps={30} width={1080} height={1920} />
    <Composition id="IsoNet" component={IsoNet} durationInFrames={285} fps={30} width={1080} height={1920} />
    <Composition id="C1a" component={Concept} defaultProps={{ k: '1a' }} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="C1b" component={Concept} defaultProps={{ k: '1b' }} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="C2a" component={Concept} defaultProps={{ k: '2a' }} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="C2b" component={Concept} defaultProps={{ k: '2b' }} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="C3a" component={MapConcept} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="C3b" component={MapConcept} defaultProps={{ star: true }} durationInFrames={30} fps={30} width={1080} height={1920} />
    <Composition id="IsoMove" component={IsoMove} durationInFrames={555} fps={30} width={1080} height={1920} />
    <Composition id="IsoCity" component={IsoCity} durationInFrames={390} fps={30} width={1080} height={1920} />
    <Composition id="IsoHookCine" component={IsoHookCine} durationInFrames={468} fps={30} width={1080} height={1920} />
    <Composition id="IsoFullCine" component={IsoFullCine} durationInFrames={1245} fps={30} width={1080} height={1920} />
    <Composition id="IsoHookView" component={IsoHookView} durationInFrames={468} fps={30} width={1080} height={1920} />
    <Composition id="IsoFullV3" component={IsoFullV3} durationInFrames={1245} fps={30} width={1080} height={1920} />
    <Composition id="FiberCut" component={FiberCut} durationInFrames={78} fps={30} width={1080} height={1920} />
    <Composition id="RouterCut" component={RouterCut} durationInFrames={72} fps={30} width={1080} height={1920} />
    <Composition id="Finale" component={Finale} durationInFrames={90} fps={30} width={1080} height={1920} />
    <Composition id="World" component={World} durationInFrames={213} fps={30} width={1080} height={1920} />
    <Composition id="WorldAll" component={WorldWeb} defaultProps={{ mode: 'all' as const }} durationInFrames={96} fps={30} width={1080} height={1920} />
    <Composition id="WorldCut" component={WorldWeb} defaultProps={{ mode: 'cut' as const }} durationInFrames={96} fps={30} width={1080} height={1920} />
    <Composition id="SeaA" component={SeaA} durationInFrames={99} fps={30} width={1080} height={1920} />
    <Composition id="SeaCut" component={SeaCut} durationInFrames={54} fps={30} width={1080} height={1920} />
    <Composition id="Packets" component={Packets} durationInFrames={156} fps={30} width={1080} height={1920} />
    <Composition id="London" component={London} durationInFrames={120} fps={30} width={1080} height={1920} />
    <Composition id="EndCardP2" component={() => <EndCard p3 />} durationInFrames={108} fps={30} width={1080} height={1920} />
    <Composition id="EndCard" component={EndCard} durationInFrames={108} fps={30} width={1080} height={1920} />
    <Composition id="TailFilm" component={TailFilm} durationInFrames={TAIL_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="PovHi" component={PovHi} durationInFrames={132} fps={30} width={1080} height={1920} />
    <Composition id="IsoFullHi" component={IsoFullHi} durationInFrames={1245} fps={30} width={1080} height={1920} />
    <Composition id="Pov" component={Pov} durationInFrames={90} fps={30} width={1080} height={1920} />
    <Composition id="IsoCity2" component={IsoCity2} durationInFrames={390} fps={30} width={1080} height={1920} />
    <Composition id="Part1Fly" component={Part1Fly} durationInFrames={PART1_FLY_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="MarkStrip" component={MarkStrip} durationInFrames={1} fps={30} width={420} height={64} />
    <Composition id="WStreet" component={() => <WideWrap><IsoFullHi /></WideWrap>} durationInFrames={1245} fps={30} width={1920} height={1080} />
    <Composition id="WCity" component={() => <WideWrap><IsoCity2 all /></WideWrap>} durationInFrames={1230} fps={30} width={1920} height={1080} />
    <Composition id="WFly" component={() => <WideWrap><Part1Fly /></WideWrap>} durationInFrames={PART1_FLY_FRAMES} fps={30} width={1920} height={1080} />
    <Composition id="CityAll" component={() => <IsoCity2 all />} durationInFrames={1230} fps={30} width={1080} height={1920} />
    <Composition id="IsoCityPhoto" component={() => <IsoCity2 ext />} durationInFrames={840} fps={30} width={1080} height={1920} />
    <Composition id="IsoDetail" component={IsoDetail} durationInFrames={468} fps={30} width={1080} height={1920} />
    <Composition id="IsoMoveDetail" component={IsoMoveDetail} durationInFrames={504} fps={30} width={1080} height={1920} />
  </>
);
