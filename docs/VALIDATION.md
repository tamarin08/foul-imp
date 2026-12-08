# Validation — 2026-11-25

Host: Windows, Python 3.14.9 (Anaconda), Tk 9.0, Eastern Standard Time. No .NET SDK was available. The original artwork and PDN were not edited.

## Version 0.18.0 focus recovery checks

`python -m unittest discover -s tests -q` passed all 173 tests. `python run.py --self-test .runtime\focus-notice-source.json` passed the preview, confirmation, warning throttle and policy-release checks with a simulated foreground adapter. A separate Windows controller check verified that the notice appeared without changing the foreground window and that the break and pause buttons worked.

Real minimization against Steam, elevated applications and exclusive fullscreen applications remains a manual check.

## Version 0.11

The visual pass draws on Vista's reflective surface treatment, green phosphor terminal displays, and the use of fixed-width numbers on instrument panels. The references informed the mahogany trim, tinted button highlights, recessed portrait, and numeric readouts. [Microsoft's Vista overview](https://news.microsoft.com/source/2006/02/26/microsoft-unveils-windows-vista-product-lineup/) · [Computer History Museum CRT archive](https://archive.computerhistory.org/resources/access/text/2024/05/102734460-05-0001-acc.pdf#page=191) · [NASA display standard](https://www.nasa.gov/reference/appendix-f-vol-2/)

160 unit tests and the desktop controller check passed. A Windows layout probe mapped all six tabs at 920 × 700 and 1200 × 820, verified the portrait drew and the task grid and focus controls stayed visible, and checked that keyboard button activation fires once. This was a geometry and interaction check in Tk.

## Version 0.6 checks

130 unit tests passed. Added checks cover varied valid generated names, independent identities, persisted adoption/progress, migration without mood/task changes, malformed identity rejection, matching bundled source/notices and actual A/B/C eSpeak synthesis with only Windows on PATH. Speech is synthesized in memory without playback; streaming WAV header sizes are verified after normalization.

The source desktop check adopts Doctor Grub, advances lessons using interaction events, cancels the final lesson through flames, uses pet-side quick task creation/focus/completion, and reloads the saved name/tutorial progress. The source self-test independently exercises adoption and real bundled-engine synthesis. The control room is hidden at startup. These are programmatic controller checks, without screenshots or physical pointer injection; perceived tutorial layout and voice timbre still benefit from owner use.

The actual 0.6.0 EXE passed the isolated runtime check with Python/Conda removed and PATH limited to Windows. It synthesized a real PCM utterance using the included eSpeak executable, library and voice data, without playing audio or calling a system TTS engine. Adoption, all five lesson steps, saved identity, quick controllers, arcade, resize and recovery checks passed. The installed copy's hash and both normal-account shortcut targets were verified. Source and dependencies are tracked in a local Git repository on `codex/pet-first-release`; no remote is configured.

## Version 0.5 checks

123 unit tests passed. New sound-routing checks cover override precedence, exact-file audition, silent events, restoring either pack default, long-clip fallback, profile migration/round-trip and malformed mapping rejection. Source controller and self-test checks passed: the real sound cabinet saves a chosen clip and rejects long clips for reactions; flame input dismisses a real nonmodal hazard invitation; accepting that dismissed instance has no effect. The saved mapping survived profile reload. No screenshot capture or actual audio playback was used. Visual appearance and sound choices still benefit from owner audition.

The 0.5.0 standalone EXE also passed the clean-environment package check, including the new cabinet/invitation checks, all four arcade controllers, native corner resizing and profile reload. Its per-user installation was refreshed; both Desktop and Start Menu shortcut targets and the installed EXE hash were verified. The installation record is `.runtime/installed-app.json` and the runtime report is `.runtime/packaged-self-test.json`.

## Version 0.4.1 checks

117 unit tests passed, including all nine RPS outcomes, precommitted AI throws, Snake simultaneous collisions, tail movement, length/time results, draw migration, all four resize anchors and size bounds, non-mutating flame cancellation, hazard invitation acceptance/decline, size-expression groups, tiptoe transforms, and all 50 cartoon WAV formats/levels. The desktop controller check exercised all four games, native corner drags surviving refresh, slider synchronization, Snake pause on lost focus, timer cleanup on close and saved draws. The supplied archive is unchanged; source hashes and attribution accompany the runtime copies. No screen capture or audio playback was used for these checks.

## Automated domain and adapter checks

`python -m unittest discover -s tests -v` — **95 tests passed**. Coverage includes deterministic rewards, duplicate completion, satisfaction/credit bounds, overdue-once penalties, active-time decay, pause/idle/resume exclusions, unscheduled/future tasks, strict/gentle/balanced policy ordering, hysteresis, protected/exact targets, foreground identity races, last-boundary policy changes, adapter debounce, corruption recovery, stable reactions and priorities, recurring occurrences, weekday scheduling, calendar parsing/deduplication/redirect constraints, the dial hotspot, spring recovery, the 188-line bank, all twelve sound masters, gain attenuation, mute, queued-effect cancellation, cue-to-speech waiting, delayed-speech cancellation, preview/live-event isolation and bounded profile-specific Windows activation. New checks cover Casket Stack strategy/winnability, repeated-digit code scoring, invalid-input handling, cosmetic/idempotent game results, older-profile migration, challenge timing and work/rest gates, bounded animation transforms and per-user installation-copy behavior.

`python -m compileall -q src run.py tools tests` — passed.

`python tools/check-desktop.py` — passed using a disposable profile. The real Tk/controller routes loaded all ten expressions, completed a task once, redeemed leisure, paused, disabled enforcement, validated saves, and reloaded the state. Native GDI+ rendering successfully drew 128/200/384/768 px sizes and a squish transform. Surface bytes contain valid premultiplied soft alpha edges, without chroma-key compositing. No idle header was visible. Repeated previews retained recent-line history and stable IDs without changing gameplay; zero-volume controls cancelled their audio channels immediately.

The 0.3 controller check also starts/stops the talking timer, verifies dozing cancels animation, plays both ASCII games through their real UI controllers, checks repeated result callbacks do not award another win, preserves task satisfaction/credits and reloads the saved arcade record. No screen capture or physical input injection was used. Actual perceived motion, sound and game-window comfort remain owner audition items.

`python tools/verify-assets.py` — verifies original expression hashes, the common crop and all 40 RGBA runtime variants. The source icon remains in `assets/original`; the PDN remains at the owner's supplied Pictures path and was not opened.

## Observed Windows checks

The control room was launched and visually inspected at the machine's 150% scaling. Initial clipping was fixed by DPI-aware initial sizing. The revised mahogany/phosphor/smoky-purple control room and blank Canvas/calendar settings were inspected. The task editor opened. Latest minor border/spinbox style changes have controller smoke coverage.

`python tools/check-windows.py` in a normal, approved Windows process confirmed notification-area icon creation/removal and offline Windows speech synthesis into a nonempty 22,050 Hz mono WAV without playing audio. Idle/session and monitor-work-area probes succeeded. Foreground identity resolved in an earlier normal-session probe; a later probe returned unavailable as the foreground changed, which the adapter treats as allow. The sandbox itself denies notification-area creation (Windows error 5) and speech access; these are host sandbox limitations, not a requirement to change Windows security settings. The app displays adapter/tray status and falls back to text. The command also tests synthetic user-scoped DPAPI credential round-trip without using any real feed or network.

## Remaining manual checks

- Physically click the native pet's dial at several sizes; press/drag the body; confirm spring behavior and right-click transparency across monitors/DPI levels. Automated checks cover the normalized hotspot and native rendering, not the entire pointer interaction path.
- Audition A/B/C and stop/mute during playback. Windows synthesis was verified, but the intended voice timbre has not been listening-approved. Bundled eSpeak NG now has actual synthesis coverage for all three presets; listening approval remains pending.
- Explicitly opt in a disposable game/test executable, start Preview mode, then verify a real minimize-only intervention. Actual Steam/game minimization, fullscreen/elevated app limitations and repeated target attempts have not been exercised against the owner's apps.
- Lock/unlock and sleep/wake with focus/voice active; display/monitor removal while dragging; Explorer restart and tray recreation; high-contrast/screen-reader access.
- Connect a school-permitted Canvas feed or import a real `.ics` file, check the institution's coverage, refreshes and changed deadlines. No FIU connection or API authentication was performed. Feed parsing/credential protection have isolated coverage; live school/network behavior is unverified.
- Browser enforcement, a registered installer/uninstaller, startup registration, speech coloration, full task-template/calendar recurrence expansion and work statistics are not shipped. Per-user app copying and Desktop / Start Menu shortcuts are supported; arcade results persist.

## Windows application packaging

`dist/0.3.0/Foul Imp.exe` is a self-contained x64 Windows GUI build using PyInstaller 6.22.3. It includes Python/Tk, native pet resources, the sound bank, dialogue, timezone data, the shortcut helper and runtime notices. The PE is verified as Windows GUI subsystem 2 (no console), with Foul Imp product/version/icon resources, an `asInvoker` manifest and PerMonitorV2 awareness. It needs no externally installed Python. Versioned output avoids overwriting an EXE that Windows has locked while running; `latest.json` identifies the release and build metadata records its hash.

`tools/check-package.py` ran the real EXE with Python/Conda variables removed, PATH restricted to Windows directories, and a separate working directory. Its disposable-profile checks loaded the bundled resources, rendered the native alpha pet, exercised talk/doze animation and both ASCII games, acknowledged the profile-specific reopen message without broadcasting to other windows, exercised idempotent rewards/recurrence/transparency/pause, reloaded state, and round-tripped a synthetic DPAPI credential. No screenshots, real Canvas requests or audio playback were involved. The report is `.runtime/packaged-self-test.json` and build details are in `dist/build-info.json`.

The user reported a yellow display border after visual inspection. The Node computer-use session was reset to end the capture session. The user then confirmed the yellow border was gone. No Windows privacy/security setting was changed, and subsequent checks did not use screen capture.

Version 0.3 was installed for the current Windows account into `%LOCALAPPDATA%\Programs\Foul Imp\0.3.0-56049300\Foul Imp.exe`. The installed EXE's SHA-256 matches the verified build (`56049300426599e3284c8579ca8d523996a4e04b5f5fc9198311da00ed54ad78`). Both the redirected OneDrive Desktop shortcut and Start Menu / Programs / Foul Imp shortcut were reread through Windows Script Host: files and targets exist, targets point at this installed EXE, and arguments are empty. The installation result is `.runtime/installed-app.json`. No administrator installation, automatic startup or registry change was added.

These results describe a working first prototype, not completion of the full reference master specification.

## Version 0.6.1

138 unit tests passed, including audio defaults, saved mute, unmute level restoration, contextual menu states, profile-scoped bounded shutdown, distinct/bounded speaking transforms for all ten expressions and reduced-motion/rest precedence. The desktop controller rendered all ten speaking poses, invoked mute/unmute and verified saved state. Source self-test passed with bundled offline synthesis.

The actual 0.6.1 EXE passed the clean-environment runtime checks, including native rendering of all ten speaking transforms and mute/unmute. The installed hash and both shortcut targets were verified in the normal Windows account. The owner's existing profile was explicitly updated to speech/effects on with the bundled engine, without starting the pet; no Foul Imp processes remained after installation.

The owner requested shutdown. The running 0.4.1 copy did not respond to its graceful WM_CLOSE request; only the processes with that exact verified installed path were closed. The new release is left stopped.

## Version 0.7

145 tests passed. Added checks cover every part of the widened menu rectangle, menu priority over corner zones at small sizes, immediate resize expression direction/strength, jittered idle chatter, focus/rest/busy/opt-out gates, no offline catch-up, settings migration, and colored PCM duration/peak bounds. Controller checks verify a real idle reaction, bubble alpha at 20/50/100%, and native resize faces before release and through app refresh. All three voice variants synthesize offline. A local voice preview was generated without playing audio. The source self-test passed with colored speech, idle routing, matched alpha and live resize checks. No screenshot capture was used.

The actual 0.7.0 EXE passed the clean-environment runtime checks. The installed EXE hash and both shortcut targets were verified in the normal Windows account. No personal profile values were overwritten and the app was not automatically launched. The perceived voice timbre remains a listening choice; programmatic checks establish actual synthesis, valid PCM, bounded peaks and preserved timing.

## Version 0.8

149 tests passed. Added checks cover B as default, all presets in a faster/higher family, independent saved voice seeds, deterministic generated voice commands, legacy migration and invalid seed rejection. The desktop controller confirms the adopted seed matches the preview draft, survives reload, and measures centered bubbles with increasing font sizes at 128/256/512 pixels. No screenshot capture or audio playback was used.

The 0.8.0 standalone EXE passed the isolated package/runtime check, including real generated-voice synthesis and identity persistence. Distinct voice seeds were also verified to produce distinct PCM output. The installed hash and both shortcut targets were verified; no personal profile was overwritten and the app was not automatically launched.

## Version 0.9

156 tests passed. Added checks cover cosmetic care, throttling, persisted affection/energy, recovery and no offline neglect, old-profile migration, malformed care data, native PCM finish/cancel/error cleanup, cancellation before opening the device, real offline synthesis routed through a fake native player without audible output, audio envelope availability and mood-based delivery changes. The desktop controller scratches/feeds the pet, rejects repeated care, preserves task scores and reloads the saved care. A separate real native-device probe accepted and cleaned up a 50ms silent PCM buffer. No audible voice was played and no screenshot capture was used. Subjective voice quality and new gestures remain owner-audition items.

The corrected 0.9.0 packaged EXE passed the isolated runtime check, including persisted pet care. Care intentionally defers chatter; the self-test explicitly schedules its independent chatter check after the care check. Both normal-account shortcuts and the installed hash were verified. No personal profile was overwritten and the pet was not automatically launched. The dialogue bank and writing-source files remained unchanged.
