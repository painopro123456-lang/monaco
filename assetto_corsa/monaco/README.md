# Assetto Corsa Monaco prototype package

The GitHub Actions workflow `Build playable Assetto Corsa prototype` assembles a provisional single-player hotlap package. Its track-only KN5 exporter path deliberately skips the upstream car-model wheel checklist.

## Build output
The workflow exports the Blender scene to KN5 using the pinned GPL-3.0 Blender Assetto Corsa exporter, creates a simple map preview, and packages:
- `monaco.kn5`
- `models.ini`
- `data/surfaces.ini`
- `ui/ui_track.json`
- `ui/map.png`

Download the `monaco-ac-prototype` artifact from the successful workflow run. Extract the ZIP into the Assetto Corsa installation directory so that the resulting folder is `content/tracks/monaco`.

## Current limitations
This is a provisional geometry-only hotlap prototype, not a faithful or finished 2025 Monaco recreation. The route has not been survey-verified, elevation is flat, and the package does not yet include accurate buildings, safety barriers, pit lane, AI fast/pit lanes, replay cameras, or an in-game test report. It has one start position and no pit boxes. Tunnel lights are deliberately absent.

Do not treat a successful KN5 export as proof that the track has been tested in Assetto Corsa. The package must still be checked in-game before it can be called release-ready.
