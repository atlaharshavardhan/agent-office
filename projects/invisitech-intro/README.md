# InvisiTech universal intro (17 s): voice production sheet

Reusable for every episode. Only the hologram content changes; the voices, lines and timing stay locked.

## Voices (locked)

| Character | ElevenLabs voice | Model | Settings | Post-processing |
|---|---|---|---|---|
| Chris (human) | Chris, built-in, voice ID `iP95p4xoKVk53GoZ742B` | eleven_multilingual_v2 | stability 0.5, similarity 0.75, speed 0.9 | trim silence only |
| Sarah Robo / JARVIS (robot) | Sarah, built-in, voice ID `EXAVITQu4vr4xnSDxMaL` | eleven_multilingual_v2 | stability 0.6, similarity 0.75, speed 1.0 | robot chain below |

Sarah's robot chain (ffmpeg, applied after generation, identical in every episode):

```
highpass=f=80,aecho=0.85:0.55:5|9:0.16|0.10,chorus=0.75:0.9:18|27:0.22|0.18:0.25|0.3:1.2|1.7,
equalizer=f=250:t=q:w=1:g=1.5,equalizer=f=3200:t=q:w=1.5:g=1.5,acompressor=threshold=-20dB:ratio=2.5:attack=5:release=80
```

Never swap voices: Chris is always the human, Sarah Robo is always JARVIS.

## The six clips (generated, in `dialogue/`, 48 kHz 24-bit WAV, peaks -3 dBFS)

| # | File | Character | Line | Direction | Length |
|---|---|---|---|---|---|
| 1 | 01_CHRIS_JARVIS.wav | Chris | JARVIS! | Natural call to a familiar assistant across the workshop | 0.56 s |
| 2 | 02_SARAH_ROBO_RESPONSE.wav | Sarah Robo | Yes, boss. What can I do for you? | Friendly, attentive, slight warmth on "boss" | 1.90 s |
| 3 | 03_CHRIS_EXPLORING.wav | Chris | What are we exploring today? | Curious, conversational, not presenter-like | 0.91 s |
| 4 | 04_SARAH_ROBO_DISCOVERY.wav | Sarah Robo | I've got something interesting for you, boss. | A little mysterious and enthusiastic | 2.25 s |
| 5 | 05_CHRIS_SHOW_ME.wav | Chris | Alright. Show me. | Short, confident, decisive | 0.88 s |
| 6 | 06_SARAH_ROBO_RIGHT_AWAY.wav | Sarah Robo | Right away, boss. | Calm, quick, assured | 1.22 s |

Sarah's lengths include a 0.3 s tail for the robot echo. All lines fit their windows at natural speed; nothing was sped up.
`00_FULL_INTRO_DIALOGUE_17s.wav` is all six placed on the 17 s timeline.

## Timeline (as placed in `invisitech_intro_17s.mp4`)

| Time | Picture | Audio |
|---|---|---|
| 0.0-2.0 s | Chris working at the bench | 0.50 s: clip 1 "JARVIS!" |
| 2.0-4.0 s | Robot floats in, name label appears | no dialogue |
| 4.0-7.5 s | Robot faces Chris, eyes light up | 4.80 s: clip 2 (ends 6.70) |
| 7.5-9.8 s | Chris turns to the robot | 7.60 s: clip 3 (ends 8.51) |
| 9.8-13.0 s | Robot, playful eye animation | 9.90 s: clip 4 (ends 12.15) |
| 13.0-14.0 s | Chris | 13.10 s: clip 5 (ends 13.98) |
| 14.0-15.0 s | Robot projects the beam | 14.10 s: clip 6 (ends 15.32) |
| 15.0-17.0 s | Holographic globe forms | no dialogue |

Pauses between lines are 0.9-1.4 s, which reads as a natural back-and-forth.

## Syncing mouth and eyes

- Chris faces away from camera for most of the clip, so exact lip sync is not needed. Keep his head turns on his own lines (7.6 s and 13.1 s).
- The robot "speaks" with its eyes: trigger an eye pulse or smile change on the first word of each Sarah line (4.80, 9.90, 14.10 s), and a small blink or squint on "boss".
- If a future cut moves a shot, slide the whole line, never stretch the audio. Up to about ±0.3 s of drift is invisible.

## If a regenerated line runs long

Do not speed it up. In order of preference: start it up to 0.3 s earlier into the previous pause; shorten the pause after it; regenerate the take (ElevenLabs varies a little between takes). Only as a last resort, time-stretch by at most 5%.

## For each new episode

Reuse the six WAVs unchanged. Only the hologram footage after 15 s changes. Music and ambience, if any, are added in the episode mix; the dialogue files stay clean.
