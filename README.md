# Foul Imp 0.37.0

**[Download for Windows x64](https://github.com/tamarin08/foul-imp/releases/latest/download/Foul-Imp.exe)**  ·  [Visit the website](https://tamarin08.github.io/foul-imp/)  ·  [Release notes](https://github.com/tamarin08/foul-imp/releases/latest)

A haunted desktop TV with a talking pet, a calendar, focus timers and eight invitation-only games. Open the downloaded EXE to get started.

**AI agents** on the dial lets a connected Windows agent check Imp Calendar or add tasks and events. Choose permissions, save access and copy the setup message for ChatGPT Dot or Grok Bot. For local automation, choose **Copy CLI** for PowerShell or **Copy MCP config** for a stdio client. Run `FoulImpAgent.exe ai --schema` to discover tools, then pipe JSON lines to `FoulImpAgent.exe ai`. [Setup and privacy](docs/AI_AGENTS.md).


## Crash landing and farewell

On a fresh profile, the TV tumbles onto the desktop automatically. Squish it to keep its generated name and voice, or edit the name and choose Adopt. Follow the highlighted controls or choose Finish tour. **Skip intro** goes straight to naming, and **Later** leaves the pet available. Tap the dial for an optional EZ Ban Manager rehearsal, then try a focus task, a repeating reminder and a cutoff alarm. These examples never save groups or tasks. The introduction runs once per pet. Rename later in **Settings > App**.

In the Control Room, **Settings > App > Abandon Imp** starts a farewell after you confirm. **Keep my Imp**, Escape, or the flames cancel before the reset. The TV slumps, shakes, and tumbles out while the farewell gets louder within your volume limits and respects mute and Reduce Motion. A completed reset archives the old pet, tasks, calendar, and settings in a sibling `FoulImp-abandoned-...` folder, then opens a fresh arrival.

## Imp Calendar

Type “Call the office at 2:30pm” or pick an hour under **Time, repeat & priority**. Choose Daily, Weekdays or Weekly to schedule the next occurrence when you finish a task. In Year planner, **Repeat task** also sends the item to the Imp. Search for “tomorrow” or a weekday and press Enter to jump there.

Click the TV's dark brown panel or open **Imp Calendar** from the Windows Start Menu. It runs as a separate window and shares its local calendar with Foul Imp. **Today & Tomorrow** shows **Today** and **Tomorrow** side by side. Each column has its own quick-add field. Today is focused at launch. Type a task such as “Call doctor before 5 PM” to see the deadline preview, then press Enter to save it. You can also fill in the optional time separately. **Ctrl+1** focuses Today and **Ctrl+2** focuses Tomorrow. Click the action on a task row or select it and press Space to finish. Click its title to edit. Try “Walk every Friday at 8 am”. Ctrl+Z undoes the latest quick addition.

**Year planner** navigates the whole year. Search titles or ISO dates such as `2026-12-10`, or press **Ctrl+F** from either view. Add or edit timed and all-day events. ICS and CSV imports add entries and skip duplicates. CSV uses `title,date` and an optional `time` column. ICS imports dated entries and displays recurring series by their listed start. Imported events stay on the calendar until you choose **Send as task**.

Short tasks and events marked **Send as task** appear in Foul Imp. Mark a task done in either app. **Ultra Vital** makes it a priority from its scheduled day and uses the existing opt-in enforcement settings. In Balanced or Strict mode it restricts selected distractions from the start of that day until completed, deferred or cleared. Gentle mode gives a reminder. Preview, Pause, earned leisure and protected apps retain priority.

In Year planner, an Ultra Vital task can have a focus cutoff. Foul Imp sounds a Windows alert 30 minutes early, then shows a full-screen task prompt at the cutoff. Mark the task done or use Escape to pause for 15 minutes.

Task alerts use the original dial click, a one-second fade for other playing Windows audio sessions, and a temporary voice boost. The pet glitches briefly unless Reduce Motion is enabled. Muting or cancelling an alert releases the audio mix.

Open **EZ Ban Manager** from the pet's round dial menu or **Settings → Focus**. Create groups such as Games or Streaming and switch each group on or off. Existing selections appear under **Ungrouped**. Add several EXEs at once, capture a running app, or move selected apps between groups. An app stays selected as long as it belongs to an enabled group or Ungrouped.

Double-click a matched Steam title to add it. Choose **Block now** and **Save changes** to minimise selected foreground apps even without a task. **Focus rules** uses your configured focus policy. **Preview** detects without minimising. **Off** saves the list without enforcement. These controls share the master switch with configured site rules. Pause and earned breaks take precedence.

The **Steam library** picker discovers installed games from local Steam manifests on each player's PC. Use **Choose library folder** for a custom location. Search by game name, choose **Select matched games** to select the visible matches in bulk, and use **Choose another EXE** if a suggestion points to a launcher. Review the exact paths, add the selections to the current group, then choose **Save changes**. Games installed later can be added by reopening the picker. Foul Imp needs no Steam account credentials and applies the existing focus and Preview settings to saved groups.

Open **Block websites** from the dial or EZ Ban Manager. Paste a URL or type a domain. Choose whether to include subdomains, then **Save sites**. Choose **Set up Chrome** to copy the extension folder path. In `chrome://extensions`, enable Developer mode and Load unpacked, or reload an existing installation. Turn on **Foul Imp Focus** and grant access to the listed domains. Desktop enforcement must be on and Preview off. Tick **Block these sites even outside focus** for immediate rules. See [Browser setup and coverage](docs/BROWSER_CONTROLS.md).

The Control Room uses a mahogany cabinet frame, recessed green readouts, and a scanline portrait display. Green highlights primary actions and amber identifies warnings. Activity uses aligned readouts and highlights today. Task entry, adoption, the arcade and the sound cabinet share the same trim. Use Ctrl+Tab to move through the Control Room tabs.

The Activity tab shows the last seven days of focus time and completed tasks. Focus time counts when the timer advances and is stored locally for up to 90 recorded days. It starts recording in this release. Past task completions use their saved dates. Open Activity from the pet menu.

Choose a task template when adding a task from the dial or Control Room. Templates fill in common sizes and repeat schedules, and every field is editable. The Today screen shows pet mood, energy and bond. Its task list scrolls and uses color to distinguish active, overdue and completed work.

The dial now has **Look after him…** with antenna scratches, static snacks and play. Affection and energy persist separately from task satisfaction. Care changes his expression and gesture; energy influences sleepy presentation, and a stronger bond warms wake/preen reactions. Repeated care is throttled. Energy changes only during eligible running ticks, recovers during rest, and never accrues offline neglect. These pet stats do not block apps or grant task rewards.

Idle life now includes stretches, yawns and nuzzling responses, using the original artwork. Small idle gestures occur roughly every 45–90 seconds while eligible; focus suppresses them. Care quiets chatter briefly. Pending challenge and task-entry windows now suppress idle interruptions too.

Bundled speech uses native, cancellable per-utterance PCM playback rather than starting PowerShell for each line. Speaking motion follows the actual audio loudness, and delivery shifts subtly with the current expression while keeping the individual generated voice. Windows voice remains an optional alternative. The synthesis engine is still eSpeak NG; this release improves responsiveness and expression, not neural voice realism.

Dialogue rewrites are on hold pending owner examples. The character direction is recorded in docs/CHARACTER_AND_SOUND.md; the dialogue bank is unchanged in this release.

The dialogue bubble uses bold, pale mint text on a dark background, with compact proportions. Text, padding and wrapping adjust while you drag. Right-click the Imp and choose **Dialogue text**, or open the same controls in **Settings → Pet**, to choose Standard, Large or Extra large and preview the result silently. The bubble follows the opacity of the rendered pet, including rest and notification fades.

The TV starts its spring on the first frame after you release a resize corner or the size slider. The wobble gets stronger with the total size change and with faster movement just before release. Growing overshoots outward and shrinking tucks inward before landing at the saved size. Reduce Motion skips the spring.

B is the default voice style. A/B/C now share the faster, higher gremlin family. Each imp has a saved random voice seed controlling variant, pitch, speed and spacing. Adoption generates name and voice together; Summon another imp rerolls both, Hear the little menace previews the draft voice, and adoption saves exactly that seed. Existing imps receive a voice once on migration and start in style B; subsequent user choices persist.

Edit [Foul Imp British Dialogue.txt](Foul%20Imp%20British%20Dialogue.txt) and run `python tools/write-dialogue.py` to update the 280 reactions in 24 groups. Keep line order to preserve expression pairings. Rebuild the EXE to ship changes.

The dark brown panel opens Imp Calendar. The round channel dial opens the pet menu and has a larger rectangular click area. Click between nearby wisps to cancel the current performance. The dial and panel show a hand cursor, and the corners show resize arrows. Corner dragging changes his face immediately, including when you reverse direction; release-time lines remain. Dialogue bubbles share the pet opacity, including the resting dim.

Occasional idle chatter is now implemented: every 3–6 minutes at an eligible moment, with separate pleased/irritable/furious line pools and recent-line avoidance. It waits during focus (except earned leisure), sleep/idle, pause, another reaction, speech preparation, games, tutorials and pointer interaction. Flames cancel chatter and defer the next line; Settings has an independent chatter toggle.

Bundled presets now use distinct eSpeak variants and optional CRT speaker coloration (band-limiting, gentle saturation and a restrained tremolo). Timing is preserved and peaks are not boosted. Settings can disable coloration. The voice remains intentionally synthetic; no cloud voice service is used. The dialogue bank now has 280 lines.

Mood is currently task-driven satisfaction, not a hunger/energy/bond simulation. Satisfaction begins at 70, completed tasks add 10/20/30, eligible active work decays by 2 per 15 minutes, and an overdue penalty is applied once. Presentation bands are 70+ pleased, 40–69 irritable, and below 40 furious. Idle faces, chatter and squish temperament use those bands. Games, resizing and flame cancellation do not change satisfaction. Temporary event expressions override the baseline; policy and mood presentation remain separate.

Speech and effects default to **on** for new profiles. Right-click offers **Mute speech and sounds**, **Unmute speech and sounds**, and transparency. Mute stops both channels immediately and persists. Unmute restores audible levels when a slider was zero; other volume levels are preserved. Saved mute choices survive restart.

All ten expressions have distinct, subtle speaking squishes: neutral flutter, gloating stretch, jovial bounce, smug lift, peeved compression, frustrated tremble, disappointed sigh, questioning stretch, sobbing wobble and bewildered stutter. Transformations stay within 3% of normal size. Reduce Motion and rest suppress them; no new graphics are used. The maintenance command `--quit` requests save-and-exit for only the matching profile.

**Your own desk tyrant.** Every local profile now has its own saved imp identity and name. A pet-side adoption card offers random names, custom naming and an explicit voice audition. Five short lessons respond to real squish, resize, dial and flame interactions. You can skip a trick, return later or replay the guide. Lessons never add real obligations or rewards.

**Pet first.** Launching starts the pet with the control room hidden. Click the brown panel for Calendar and quick entry. The dial opens Control room, focus and pet care. Rename the pet in Settings → App. Advanced schedules, imports and settings remain in Control room. Right-click offers audio mute/unmute and transparency; flames cancel current event states without erasing mood or tasks.

**A real bundled voice.** eSpeak NG 1.52.0, its voice data, required runtime DLLs, licenses and matching source archive are inside the EXE. No speech-engine install, account or internet is needed. New profiles select the bundled engine; existing voice preferences are preserved. Speech starts on for new profiles; use the dial toggle, right-click mute, or Settings to change it. The adoption card can audition it. Three presets shape the synthetic voice. See `docs/BUNDLED_VOICE.md` for provenance and validation.

Version 0.5 adds **Settings → Audio → Open sound cabinet**. Preview all 62 clips, select a reaction, then use a clip, silence that reaction, or restore its pack default. Choices save immediately and survive restart. Reaction clips are limited to two seconds; longer clips remain available for preview so speech can start promptly. A specific reaction choice overrides the general cartoon/original pack toggle. **Speak this line** uses the configured reaction sound, while direct clip preview plays exactly the selected file. Pause, mute and volume controls retain precedence.

The hazard invitation is now a themed, nonmodal Imp window. You can click the flames to dismiss it; its closed buttons cannot launch a stale challenge. Pause and disabling invitations also dismiss it. Cancelling a performance defers the next idle gesture briefly, so another performance does not immediately replace the one you stopped. Task and mood values are preserved by flame cancellation.

Latest changes: resize reactions, rare tiptoe challenges and flame cancellation. Growing the TV selects gloating/smug/jovial expressions; shrinking selects frustrated/peeved/disappointed expressions, without changing satisfaction. The 20-second challenge performance stretches him up onto his toes with challenge dialogue. Squishing him during it opens an exaggerated hazard-warning invitation; accepting starts the offered game. Clicking visible flames stops audio, dialogue, animation and an active arcade event, without resetting satisfaction, credits, tasks or focus. The original size slider and cabinet corner drags both give size reactions.

The supplied **50-clip cartoon pack** is available alongside the twelve original effects. Settings → Audio offers numbered auditions and **Use supplied cartoon clips for reactions**; uncheck it to restore the original reaction sounds. Short clips are provisionally assigned to reactions, with full-length clips retained for audition. Levels are attenuated below -6 dBFS with short endpoint fades. The source ZIP in Downloads is untouched. Cartoon pack attribution and the original archive readme are bundled under `assets/audio/sfx/cartoon/`; these third-party clips are separate from the CC0 originals. The archive states CC BY-NC 4.0, and the [source page](https://orangefreesounds.com/cartoon-sound-effects/) notes third-party cartoon origins; commercial redistribution rights are not established. The current dialogue bank has **202 lines across 21 groups**.

A Windows desktop application using the owner's original CRT gremlin artwork. The control room uses phosphor green, mahogany and smoky purple, with beveled glass controls and moderately rounded corners. Features include ten expressions, a draggable per-pixel-alpha pet with corner resizing, squish and talking animations, idle behaviors, eight ASCII minigames, recurring tasks, satisfaction, earned leisure, a focus timer, 280 original macabre dialogue lines, 12 original royalty-free sound effects, offline voice audition, opt-in foreground-app friction, and an optional calendar inbox.

**Enforcement starts disabled. Preview mode starts on. Site controls require separate opt-in in Foul Imp and Chrome.**

## Run

Double-click **dist/0.37.0/Foul Imp.exe**, or use the **Foul Imp** Desktop / Start Menu shortcut after installing. The control room's Settings → App page offers **Add app shortcuts**: it copies the EXE into `%LOCALAPPDATA%\Programs\Foul Imp` and adds both shortcuts for your Windows account. Installation needs no administrator access and does not enable automatic startup.

It is a self-contained Windows x64 GUI application with Python, Tk, icon, version metadata and timezone data bundled. No Python installation, command, console window or account is needed. Quit an older version from its tray before upgrading. Reopening a current copy brings its existing control room forward instead of opening another writer to your profile. An older/unresponsive copy produces an explicit recovery message. Your profile remains in `%LOCALAPPDATA%\FoulImp`.

Releases are stored in versioned folders so a running older EXE cannot block the new build. `dist/latest.json` identifies the latest release, and `dist/Foul Imp.exe` is refreshed as a convenience alias when Windows permits it. Build metadata includes the release EXE's SHA-256 hash.

To upgrade from a release file, open **Settings → App → Install update from file** and select the release's `Foul-Imp-<version>-update.zip`. Use a release from a source you trust. Foul Imp checks the file's checksum and Windows version information before updating the shortcuts. It closes after the update so you can reopen it from your usual shortcut. Previous app copies and your profile stay in place. This flow works offline. Automatic update checks need a published release feed.

Share the versioned EXE to distribute the Windows x64 app. Each Windows account creates its own local profile on first launch. Steam libraries, selected apps and other user settings are read or saved at runtime.

**Start Foul Imp.vbs** now prefers the built EXE and falls back to Python when no build exists. Developers can use **Start Foul Imp.cmd** or the command below to run from source with diagnostics; source execution needs Python 3.11+ with Tk. The desktop pet works offline; only an explicitly configured calendar-feed scan uses the network.

```powershell
python run.py
```

Click the TV's **dial/channel-switcher zone** to open the pet menu. Press elsewhere on its opaque artwork to squish it, or drag to move it. Right-click the pet to choose transparency (solid through 80% transparent). Right-click the Windows notification-area icon for **New task**, **EZ Ban Manager**, **Mute**, **Unmute**, **Cancel pet performance**, **Pause**, **Disable enforcement** and **Quit**. With the keyboard, press **Win+B**, select Foul Imp, then press **Shift+F10** for the menu or **Enter** to open the Control Room. If the icon is hidden, open the tray overflow and select it there. [Windows keyboard shortcuts](https://support.microsoft.com/en-us/accessibility/windows/keyboard-shortcuts-in-windows)

Closing the Control Room leaves the pet running. Quit exits the app. Escape pauses and Ctrl+Q quits while an Imp window has keyboard focus.

Resize by dragging any of the **four wooden TV frame corners**; the cursor changes to a diagonal resize arrow. Proportions stay fixed, the opposite corner stays anchored until screen-edge clamping is needed, and the final size is saved and reflected in Settings. The range is 128–768 pixels, also available through the size slider. The dial still opens the panel, body presses squish, body drags move, and right-click still adjusts transparency. Native Windows per-pixel alpha replaces the magenta color key, so soft PNG edges do not acquire a pink outline. Squish stretches the existing sprite and springs back in about 0.65 seconds, with no generated artwork or extra sprite files. A squish may trigger a proud, peeved or outraged expression/line based on the current satisfaction context; it has no mechanical penalty or reward. Reduce Motion removes the spring animation. There is no idle click-to-open header; the separate bubble appears only for actual dialogue or an explicit preview.

## Pet behaviors and ASCII arcade

Talking adds a small speaker-like flutter to the existing TV artwork while the voice backend is active. With speech off, the flutter follows the displayed dialogue. The Imp also preens, inspects, boasts and sulks, and dims into a stationary doze during pause, idle/lock. Reduce Motion disables these transformations. No new graphics or mouth sprites are generated.

Squish the Imp during his 20-second tiptoe invitation. He chooses a single game. Accept or dismiss it. There is no game launcher, boss picker or retry.

- **VS RPG** gives you six turns against a surprise disguise. Guard Lord Dong’s toll, repair when His Reflection lights up, switch off Baron von Moth’s lamps or replay your moves backwards for The Director. Press Hint for a free suggestion. READ in the log means he saw your move and chose his best reply.
- **Dead Air** asks you to leave the last fuse to him.
- **Drop Three** lets you drop counters into four columns. Connect three in a straight line.
- **Ratings War** gives you seven coins for five TV slots. Bids cost coins even when you lose. The biggest audience wins.
- **Dial Hunt** narrows the search for a hidden station after every guess. Both players share the clues.
- **High Voltage** is a dice race to 20. Bank points before a one wipes out your turn.

Easy / Medium / Hard odds are 60/30/10 when pleased, 25/50/25 when irritable and 10/25/65 when furious. Random / strategic / read odds are 65/30/5 on Easy, 30/55/15 on Medium and 10/55/35 on Hard.


- **Rock / Paper / Scissors**: you versus the Imp, first to three wins. R / P / S or buttons. The basic AI commits a random throw before you choose; tied throws do not score.
- **Snake: Graveyard Duel**: two snakes share one ASCII arena. You are `@` with `o` body; the Imp is `X` with `x` body; eat `*` to grow. Arrows / WASD steer, buttons also work, and Space starts/pauses/resumes. Start explicitly when ready. The basic AI chases food and avoids occupied space. Walls/body collisions lose; simultaneous crashes draw. Surviving 240 ticks (about 38 seconds of play) compares lengths. Switching away pauses, and closing cancels the game timer.

Wins, losses and draws persist. Results grant bragging rights and reactions; task satisfaction and leisure credits are unchanged. Automatic invitations now pick versus games. Snake uses only its own window's keys; there are no global game controls.

By default the Imp waits at least 30 minutes between challenges, then offers one when free time is available. The Imp stretches up and speaks when he has an invitation. They never start a game automatically. Focus sessions and active obligations defer invitations unless earned leisure is active. Settings offers separate idle-behavior and invitation toggles, plus a 10–120-minute invitation interval. Dismiss an invitation with **Tell him to wait**. Resuming from rest defers the next invitation rather than replaying missed ones.

Add a task, select its size, and optionally schedule a start/due time in `YYYY-MM-DD HH:MM` Windows local time. Blank dates mean unrestricted backlog. Start a focus session on a selected task to activate it immediately. A finished timer asks you to confirm completion; it does not claim to verify your work or silently award anything. Completed/skipped tasks stay in the history.

Tasks can repeat **daily, weekdays, or weekly**. Completing or skipping an occurrence creates exactly one next occurrence at the same Windows local wall time, after the current time. Offline missed days are not backfilled into a penalty backlog. Each occurrence has its own ID, reward flag and deadline penalty. This first recurrence model waits for completion/skip rather than accumulating multiple unfinished daily copies.

Small/medium/large completion grants +10/+20/+30 satisfaction and +5/+15/+30 leisure minutes, once. Satisfaction starts at 70 and is capped at 100. Credits are capped at 120. Redeem 5–30 minutes explicitly; credit is deducted immediately and the break expires at its persisted UTC deadline. Breaks do not auto-renew. No active obligations means access is allowed even at zero satisfaction.

## Canvas without extensions

The **Canvas & calendar** tab has a blank, editable school URL. Nothing is prefilled for FIU and no account is connected automatically. The school URL is a modular setting; it does not grant access to private assignments.

The first supported route is a school-permitted Canvas **Calendar Feed**: copy its private HTTPS iCal URL into Foul Imp locally, save it, and optionally enable a refresh every 15 minutes while the app is running. This uses a read-only HTTP request, with no browser extension, browser cookies, password capture, or automation of login. The private feed URL is encrypted using current-user Windows DPAPI in `calendar-feed.dpapi` and excluded from profile exports. Cross-origin redirects are rejected to avoid forwarding the private feed to another service. Never paste a private calendar URL into chat.

If FIU also disables calendar-feed export, use **Import local .ics** for a calendar file the school allows you to export, or create tasks manually. The app does not install an extension or claim that an API token is permitted. A future richer API adapter would require school-permitted personal tokens or an approved OAuth application; it is not implemented.

Scans populate a review inbox. Choose **Adopt selected as tasks** to explicitly add obligations; scans never grant completion rewards, mark work submitted, change existing tasks, or create restrictions by themselves. Stable calendar UIDs prevent duplicate adoption across repeated scans or a local/exported copy of the same feed. Date changes for an already adopted task currently need a local edit. The Windows EXE bundles timezone data for named feed timezones. Source execution needs the `tzdata` package for named zones; the common UTC Canvas feed and local floating dates work without it.

Canvas documents that its [calendar iCal feed includes events and assignments](https://community.instructure.com/en/instructure/kb/articles/662804-how-do-i-view-the-calendar-ical-feed-to-import-and-subscribe-to-an-external-calendar). Coverage is incomplete: [personal To Do entries are excluded](https://community.instructure.com/en/kb/articles/662791-how-do-i-add-a-to-do-item-in-the-calendar), and a calendar import does not establish submission status. FIU's actual feed availability has not been verified with a connected account. See `docs/CANVAS_STRATEGY.md`.

## Voluntary app controls

In Settings choose an exact `.exe` for each app you want to opt in. Steam and each game are separate targets. Enable enforcement while keeping Preview on to inspect matching foreground detections. Turn Preview off yourself to allow minimization.

- Gentle: warning only.
- Balanced: warn below 60, restrict below 40; release at 45. Thresholds are editable.
- Strict: restrict selected apps during a focus session, plus the balanced satisfaction rule.
- Pause, earned leisure, and no obligations override restriction.

The adapter rechecks foreground HWND, PID, executable path and elevation, and reevaluates live policy before requesting minimization. It skips unavailable/elevated windows and throttles attempts to a window to once per 15 seconds. A denial reaction requires subsequent confirmation that the same PID/window is minimized. Unconfirmed requests never produce victory dialogue or an extra penalty. No process is terminated. Windows system paths, browsers, shells, recovery/accessibility tools and the Imp's Python processes are protected.

Live focus reminders and confirmed minimizations show a small notice with **Tasks**, **Take 5 min**, **Pause 15 min** and **Dismiss**. The break action requires five banked minutes. The notice closes when the policy clears or after 14 seconds. Preview keeps its result in the Control Room.

This is voluntary friction. Exclusive fullscreen, elevated applications, renamed/changed executables, already playing background audio and unselected apps remain outside reliable coverage. Foreground identity can change after the final Win32 check; there is no atomic Windows operation combining identity verification and minimization. No system security setting, user file, hosts/DNS setting, or browser configuration is changed.

## Character and audio

Character lab previews every existing expression and simulated event without changing gameplay or permissions. Manual previews expire after five seconds. Preview selection has its own recent-line history and shows the stable line ID. **Speak this line** explicitly auditions the displayed line with its sound cue and current voice settings; ordinary previews stay silent. Real reactions hold for 4–9 seconds according to line length, plus their cue duration, use event priorities, cooldowns and deduplication, and avoid the last three lines when alternatives exist. Dialogue has no influence on rewards.

There are **12 original CC0 sound effects**: power-on, completion, grudging release, denial, squish, focus start/end, break start/end, missed deadline, error and dial click. These are original procedural synthesis, with no downloaded sample or game-audio provenance. `assets/audio/LICENSE.txt` contains the royalty-free dedication; `assets/audio/sfx/manifest.json` records hashes, duration and measured peak levels. Masters are 48 kHz stereo PCM, shorter than one second, with attack/release fades and peaks limited below -6 dBFS. Default effects volume is 25%. Effects have their own toggle, slider and audition controls. A single output slot, throttling and speech ducking keep reactions from turning into overlapping noise. Speech waits for preparation and the cue's playback-duration signal, with bounded fallback if an effect fails; cancellation releases waiting work immediately. Dragging either audio slider to zero cancels that channel immediately and saves the setting. The control-room **Mute all** action cancels current audio and disables speech/effects together; subtitles stay visible. Sound-effect playback is automatically stopped on pause, idle, lock or exit. Explicit audition is available unless paused. See `docs/CHARACTER_AND_SOUND.md` for the writing and sound direction.

Speech is off by default. Settings provides the same five audition lines for A (Smug), B (Gremlin) and C (Deadpan), a volume slider and Stop Audio. Audition explicitly plays even when automatic speech is off, but not during pause. Playback stops on pause, mute, exit, lock/idle and a detected resume gap.

Bundled eSpeak NG provides synthetic pitch/speed/gap presets without a separate installation. Its executable, voice data, runtime DLLs, notices and corresponding source archive ship with the app. Windows `System.Speech` remains an optional cadence-only alternative; an external eSpeak path is optional too. Preset A has automated synthesis coverage, with owner listening approval still pending. Playback is dry; coloration and mouth overlays remain future work. Subtitles remain available when synthesis fails. There is one cancellable speech slot, no backlog, and the TV flutter follows voice activity.

## Data and recovery

Default data: `%LOCALAPPDATA%\FoulImp\state.json`, a validated last-known-good backup, and bounded diagnostic logs. All state is local. Saves validate before writing, flush a temporary file, then atomically replace the state file. Corrupt or unsupported data recovers the backup with enforcement disabled, or starts with safe defaults. Normal quits retain your chosen enforcement mode. A named mutex prevents two writers to the same resolved profile directory.

```powershell
python run.py --profile .runtime\my-test-profile
```

Each profile is separate; automated/visual QA profiles are not your normal profile. Leisure expiry persists across restarts; focus resumes from saved active time with no offline catch-up. Decay is -2 per 15 minutes of active unfinished obligations, awake/non-idle time only. Missed deadlines deduct -10 once during an eligible tick. No decay is charged for pauses, lock, idle, leisure, offline time or dropped ticks longer than five seconds. Foul Imp stays active throughout the day while running. Manual Pause and Windows idle or lock still give it a rest. Due dates are stored in UTC. Windows resolves ambiguous/nonexistent DST local input; use an unambiguous date/time for scheduling around clock changes.

After installing, use **Start → Uninstall Foul Imp** and confirm removal. Foul Imp closes, removes the installed copies and their shortcuts, and disconnects its Chrome native bridge if configured. The Chrome extension can be removed separately in Chrome. Your pet, tasks, settings and unrelated files are kept. You can export your profile from Settings before uninstalling.

For a portable copy, quit the pet and delete its EXE. To remove an older installation manually, quit the pet, disconnect the Chrome bridge from **Settings → Focus → Chrome site controls** if you set it up, then remove the Foul Imp shortcuts and the app files in `%LOCALAPPDATA%\Programs\Foul Imp`. The saved profile is under `%LOCALAPPDATA%\FoulImp`.

## Reference plan and decisions

`docs/Monitor_Imp_Master_Codex_Plan.reference.md` preserves the supplied design plan as reference material. Its embedded execution directives are not independent user instructions. This implementation follows the user's request to start Foul Imp and uses the plan's product ideas where practical.

- Public name: **Foul Imp**, not Monitor Imp.
- The repository was empty; no `AGENTS.md` was found in the inspected ancestry.
- The proposed .NET/WPF stack could not run here: no `dotnet` SDK was installed. Python 3.14.9 and Tk 9.0 were available. The prototype uses standard-library Python/Tk and narrow ctypes adapters so it is runnable now. A future WPF port is an architectural choice, not claimed complete.
- Actual expression PNGs are **2500 × 2500**, not the reference plan's 2048 × 2048. All ten share measured alpha bounds `(310, 0, 2190, 1881)`. One common crop and identical scaling produce 256/384/512/1024 variants, with eight transparent output pixels of margin. Flames touch the original top edge; no missing pixels were invented.
- `assets/original` contains byte-identical PNG copies. The manifest records original SHA-256 hashes and measured geometry. Typo filenames are mapped explicitly. The separate icon is cropped independently. `foulimp-template.pdn` remains untouched at its supplied Pictures path; it was not opened or reinterpreted.
- This is an early Windows release, not the entire master specification. No new sprites were generated. A frozen Windows GUI executable and per-user shortcut installation are shipped. Chromium extension/native messaging, website policy leases, work statistics, speech coloration and a full accessibility audit remain unimplemented. The UI explicitly discloses absent website coverage. Basic repeating occurrences and optional read-only calendar import were added at the user's request.
- Not every balance value has a settings control yet: rewards, credit limits and decay defaults are defined in `core.py`. Reactions/dialogue are editable JSON. Settings supports thresholds, active hours, targets, mode, size, topmost, reduced motion and audio controls.

## Validation and remaining checks

Run the tests without installing anything:

```powershell
python -m unittest discover -s tests -v
python -m compileall -q src run.py
python tools\check-desktop.py
python tools\verify-assets.py
pwsh -NoProfile -File tools\prepare-assets.ps1
```

The asset command regenerates runtime PNGs and the ICO from the preserved originals using Windows System.Drawing; it is a development tool tested with PowerShell 7/.NET 10, not required at launch.

Build the EXE in an isolated environment:

```powershell
python -m venv build\packaging-env
build\packaging-env\Scripts\python.exe -m pip install -r packaging\build-requirements.txt
build\packaging-env\Scripts\python.exe tools\build-windows.py
build\packaging-env\Scripts\python.exe tools\check-package.py
```

The package check verifies the PE GUI subsystem, version, normal-user manifest and DPI metadata, then runs the actual EXE with Python/Conda/Tcl/Tk removed from its environment. `--self-test REPORT.json` uses a disposable profile and plays no audio. Runtime component licenses and the CC0 sound dedication are bundled. Build tooling is isolated from the user's Python installation.

See `docs/VALIDATION.md` for observed results and the remaining Windows verification checklist. The APIs used for foreground detection, minimization and notification icons follow [Microsoft's foreground-window documentation](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getforegroundwindow), [ShowWindow documentation](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-showwindow), and [notification-icon documentation](https://learn.microsoft.com/en-us/windows/win32/api/shellapi/nf-shellapi-shell_notifyiconw). The GUI uses [Python's Tk interface](https://docs.python.org/3/library/tkinter.html).

### Cabinet materials

The app and website share tinted [CC0 materials from ambientCG](https://docs.ambientcg.com/license/).
[Wood 049](https://ambientcg.com/view?id=Wood049) supplies the mahogany finish,
[Paper 001](https://ambientcg.com/view?id=Paper001) supplies the fibres from its displacement map,
and [Metal 032](https://ambientcg.com/view?id=Metal032) supplies the alloy finish.
The Windows build bundles the tiles from `site/` and `assets/materials/` and needs no network access for them.
