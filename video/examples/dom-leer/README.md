# dom-leer: a reference study video, recreated from OpenUI Lang

`dom-leer.oui` (22 beats, 5 screens) recreates `05-dom-leer` of a series of narrated JavaScript study videos
(code on the left, a step-by-step picture on the right, subtitles). The original is hand-scripted: absolute
coordinates per piece for every beat. Here the plan names pieces and says what is shown and lit, and the engine
(`src/engine/`) lays out and animates. Run it: `node scripts/validate.mjs`, then the worker
(`backend/scripts/render_sample.py plan.oui OUT --subject educational`).

Files: `dom-leer-edge-voice.mp4` (same voice as the original, es-ES-AlvaroNeural from Edge TTS, to compare only the
picture), `dom-leer-piper-voice.mp4` (the app's local voice, Piper es_ES-davefx-medium), `contact-sheet.jpg` (the
end of each beat, made by the worker), `comparison-original-left-recreation-right.jpg` (22 beats: original on the left, this on the right).

## How they were compared

For each of the 22 beats, one 1920x1080 frame one second after the beat starts, from the original and from the
recreation (beat starts found by detecting the subtitle changes in the original, taken from the render's own timing in
the recreation), then `ffmpeg ssim` per pair. Result: mean SSIM 0.965, minimum 0.951 (beat 4), maximum 0.971. 1.0 is
identical, so the pictures match closely but not pixel for pixel.

Known differences, looked at on the sheet:
- Beat 1: the original shows no code at that moment (the code appears with the second beat); here the code is on from
  the first beat, as the plan declares it.
- Pieces of text are not identical where the engine's layout rounds differently (tree spacing is computed from leaves,
  the original sets it by hand; node width 200 vs 190-220).
- Timing: the recreation is 72.5 s against the original's 76.8 s. The voice is the same, but sentences are spoken one by one
  and trimmed at both ends, and the pause between beats is 0.55 s.
- The tree's connecting lines stay grey as in the original; the recreation lights nothing but boxes.

## Voices (measured, not listened to)

| | Edge (original voice) | Piper (local) |
|---|---|---|
| Video | 72.5 s | 70.6 s |
| Voice only (sum of the beats) | 59.1 s | 57.1 s |
| Loudness / true peak of the file | -16.03 LUFS / -4.0 dBTP | -16.04 LUFS / -3.7 dBTP |
| Silences over 1 s | none | none |

Nobody has listened to either file. Piper's speed on this VM was about a third of real time for synthesis; its
Spanish quality is unjudged here. The engine's pronunciation list (`backend/app/video/pronunciation.py`) was applied to both.

## Render cost on the author's VM (no GPU)

1080p, 24 fps, one worker: 280 s to render 72.5 s of video (3.9x real time), 4.5 MB.
