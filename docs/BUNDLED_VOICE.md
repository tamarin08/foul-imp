# Offline voice bundle

Foul Imp bundles the unmodified eSpeak NG **1.52.0** executable, library and voice data from the [official release](https://github.com/espeak-ng/espeak-ng/releases/tag/1.52.0). It runs as a separate subprocess using `--stdin --stdout`, a fixed voice-data path and the selected pitch/speed/gap preset. User dialogue is data on stdin. No system installation, SAPI registration, account or online service is required.

`vendor/espeak-ng` includes upstream license notices, the matching corresponding source archive and Microsoft runtime redistribution notices. The source archive is bundled inside the EXE alongside the engine. `manifest.json` records hashes for the vendored files. The engine is GPL-3.0-or-later; this does not label the owner's artwork or third-party cartoon recordings as GPL. The repository is a private local development project with separately attributed assets.

Official MSI SHA-256: `7f673c709ea5dd579d3b5ebb98688cc575328a6ab7438d2bc405b88cedaeafb9`.

Corresponding source archive SHA-256 as downloaded from the upstream tag API: `2b56ec2b03a19e63ea5ead7f605a1d6adac33c19859c23a6da7b0c618fb7dddf`.

The MSI was administratively extracted into the workspace, not installed into Windows. The bundle includes `MSVCP140.dll`, `VCRUNTIME140.dll` and `VCRUNTIME140_1.dll` from the build environment's `vc14_runtime` 14.44.35208 package with its notices. Voice tests restrict PATH to Windows directories to avoid depending on the development environment.

Version 0.9 plays bundled/eSpeak PCM directly through a scoped Windows waveOut handle. It prepares the buffer, writes it, polls completion/cancellation, resets, unprepares and closes the handle. This removes per-line PowerShell audio-player startup and keeps voice cancellation independent of sound effects. See Microsoft's [waveOutWrite](https://learn.microsoft.com/en-us/windows/win32/api/mmeapi/nf-mmeapi-waveoutwrite) and [waveOutReset](https://learn.microsoft.com/en-us/windows/win32/api/mmeapi/nf-mmeapi-waveoutreset) documentation. Voice animation follows a 40 ms RMS loudness envelope; mood changes pitch and speed slightly around the pet's stable generated voice. The engine remains eSpeak NG, with deliberately synthetic timbre.

Streaming WAV headers from eSpeak are rewritten with actual PCM lengths before playback. Playback remains one cancellable utterance, with no backlog. Pause, mute, volume zero, flame cancellation and exit retain precedence. Windows voice and an explicitly selected external eSpeak executable remain optional alternatives. Automatic speech defaults on for new profiles; saved mute choices remain respected; the dial offers a speech toggle and adoption offers an explicit audition.
