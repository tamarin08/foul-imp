# Monitor Imp — Master implementation specification for Codex

**Status:** authoritative, self-contained build plan. Supersedes all earlier Monitor Imp specifications and prompts. Implement the following directly; do not require the owner to restate these instructions.

## 0. Execution instructions

Build Monitor Imp as a Windows-first, local desktop virtual pet and voluntary productivity enforcer. Inspect the repository and supplied artwork first. Reuse existing compatible code, otherwise scaffold the architecture below. Do not invent missing assets. Make reasonable implementation decisions without asking the owner to approve each phase. Record decisions and deviations in README.md. Keep each milestone runnable; continue through all feasible MVP milestones, run available tests, fix failures, and report the exact commands and remaining platform checks. Do not claim Windows behavior is tested on a non-Windows host. Only request input when an indispensable dependency or genuinely irreversible decision blocks progress; continue other work in the meantime. Voice audition is an in-app setting, not a mandatory conversational approval gate. Ship a provisional voice preset with easy A/B audition and adjustment.

The owner wants an arrogant, boastful, egomaniacal CRT gremlin, not an aristocratic demon. Reference the broad comedic egomania and manic energy of Invader Zim and the conspicuously synthetic adjustable voice aesthetic of Tomodachi Life on Nintendo 3DS. Make an original character; do not copy dialogue, extract game voices or require proprietary assets. The pet should take credit for the owner's success, celebrate its own petty victories, and become indignant when it loses authority. Emotional expression is separate from mechanical rewards and access policy.

The user owns the computer and voluntarily configures restrictions. Start with enforcement disabled; each target requires explicit opt-in. Restrictions must be reversible, local, non-destructive and recoverable. The character may pretend to be omnipotent; the software must not be.

## 1. Product requirements

The Imp lives on the desktop, tracks satisfaction when assigned work is completed or neglected, boasts about the results, and denies access to chosen distractions during active focus obligations. It is deliberately mischievous, not a generic wellness coach. Its visible expression and dialogue react to events. Completing a task earns satisfaction and discretionary leisure. It must never alter user files, end processes, interfere with unselected apps, or prevent the owner from recovering control.

Main experience:
- Small draggable transparent pet with optional always-on-top mode, scaling, monitor/DPI awareness, position persistence and tray menu.
- Click the pet to open a CRT-inspired control panel: today's tasks, satisfaction, next restriction, focus timer, earned leisure, configuration.
- Add, edit, defer, complete or skip tasks; support due times, difficulty, optional focus duration and recurring templates later.
- Explicitly configure entertainment executables and websites, active hours, enforcement level and breaks.
- Offer preview mode, clear status indicators, pause for 15 minutes, and an always-available tray Quit/Disable Enforcement action. Keep Task Manager, system UI and accessibility tools outside enforcement.
- No mandatory account, telemetry, LLM, network service or administrator privileges.

## 2. Technical architecture (proposed greenfield stack)

Windows 11, C# / .NET 10 LTS, WPF with MVVM, System.Text.Json for local persistence, xUnit for pure domain tests. Browser integration is a separate Manifest V3 Chromium extension (Chrome first, Edge after verification) and a small native messaging host. Prefer standard APIs and minimal dependencies. Use a single desktop instance and a current-user-only named pipe for local host IPC. An adapter architecture keeps platform specifics out of the game engine.

Suggested repository:

```text
MonitorImp.sln
src/
  MonitorImp.Core/           # tasks, mood, rewards, policy, dialogue
  MonitorImp.Desktop/        # WPF shell, pet window, tray, control panel
  MonitorImp.Windows/        # foreground app adapter, idle/session handling
  MonitorImp.NativeHost/     # Chromium stdio bridge to the desktop app
browser-extension/          # manifest, worker, blocked page, options
assets/
  original/                 # keep user PNGs unchanged
  sprites/                  # derived runtime assets and manifest
  icon/                     # ICO + PNG sizes
  dialogue/                 # event-keyed JSON dialogue
  audio/                    # voice definitions, optional effects
 tests/                     # core tests, adapter fakes, extension tests
 tools/                     # asset prep, dev setup and cleanup
 README.md
```

Core modules:
- `TaskService`: task lifecycle and idempotent completion.
- `MoodEngine`: mechanical satisfaction changes and restriction hysteresis; no UI dependencies.
- `RewardLedger`: earned leisure credits and active leisure expiration.
- `PolicyEngine`: pure decision function returning allow/warn/restrict plus reason, given mode, targets, obligations, schedule, satisfaction and rewards.
- `FocusService`: timers and session completion using an injectable clock.
- `DialogueEngine` and `ReactionEngine`: event-driven lines, context-derived temperament, expression selection, priorities, cooldown and seeded random selection.
- `VoiceDirector`, `IVoiceSynthesizer`, `IAudioPlayer`: offline speech, auditable settings and cancellable playback; see section 8.
- `PetPresenter`: expression priorities, animations, view model and accessible text.
- `IActivityMonitor` / `IEnforcementAdapter`: detection and narrowly scoped interventions; mockable.
- `StateStore`: versioned JSON, atomic writes, last-known-good backup and safe recovery. Store in `%LOCALAPPDATA%/MonitorImp/`; never save full browsing histories or unrelated window titles.

## 3. Artwork and presentation

The provided ten expressions are 2048×2048 RGBA with the same alpha bounding rectangle `(254, 0, 1794, 1541)` in Pillow coordinates. The icon is separate and stylised. The flame touches the top edge in the source art; do not invent missing pixels. Keep originals, use one common crop rectangle (or keep full canvases) for every expression, and scale all identically. For a common crop, preserve some padding, including transparent top padding as appropriate; generate 512 and 1024 px runtime variants with alpha-preserving resampling. Do not crop frames independently. Use a manifest and explicitly map the existing filenames, including typos:

| Expression ID | Original file | Typical use |
|---|---|---|
| gloating | foulimp-gloating.png | blocked attempt, punishment success |
| jovial | foulimp-jovial.png | self-congratulation, successful denial |
| neutral | foulimp-neutral.png | idle |
| peeved | foulimp-peevedpng.png | lost authority, interrupted plans |
| questioning | foulimp-questioning.png | task prompt |
| smug | foulimp-smug.png | self-satisfaction, starting focus |
| sobbing | foulimp-sobbing.png | comic sulking, prolonged neglect |
| at_a_loss | foulimp-atalossforwords.png | incredulity, unexpected success |
| disappointed | foulimp-dissapointed.png | begrudging release or disappointment |
| frustrated | foulimp-frustrated.png | being ignored, failed intervention, outrage |
| icon | foulimpiconfull.png | tray/app icon |

`foulimp-template.pdn` is the editable Paint.NET source. Do not attempt to recreate the art or assume specific layers exist without opening it in a compatible editor. No new sprites are required for MVP. Later optional assets: maniacally triumphant (wide grin), incredulously offended, unbearably self-satisfied, screaming, sleeping and separate flames/screen/face/casing/shadow. The first three are priority art if the owner chooses to expand the sprite set. Optional open/closed mouth overlay for speech. No additional sprite is required for MVP. Simulate missing expressions with nearest existing asset, e.g. enraged -> frustrated, scheming -> smug, sleep -> neutral dimmed.

WPF pet: `WindowStyle=None`, `AllowsTransparency=True`, transparent background, optional `Topmost`, no taskbar entry, no keyboard focus stealing on idle. Use a hit-testable pet surface and ignore transparent background where practical. Keep context menu/tray accessible. Clamp window to work areas on monitor changes. Use low-amplitude breathing/bounce, CRT scanline overlay and short transitions, with reduce-motion and disable-effects toggles. No rapid flashing. The control panel should be dark brown/black, mint phosphor and muted purple, with readable fonts. Dialogue bubble should be separate from the sprite and never cover the whole desktop.

Priority: manual preview > explicit blocked-attempt reaction > completion reaction > deadline warning > context-derived baseline expression. Transient reactions expire in 2–5 seconds and return to current baseline; idle effects never override event expressions.

## 4. Deterministic gameplay defaults (all tunable)

Start satisfaction at 70/100. Clamp all changes. Mechanical satisfaction is an obligation-fulfillment score, not a facial-expression or personality index. A high score benefits the owner even if the Imp visibly sulks. Use the policy thresholds below, not emotional labels, for access decisions.

Task lifecycle: pending -> in progress -> completed, deferred or skipped. Track due/overdue independently. A task is an active obligation when explicitly selected for a focus session, marked due now, or past its scheduled start; future tasks alone do not trigger restrictions. If no obligation is active, entertainment is allowed irrespective of satisfaction. Unscheduled backlog items do not accrue decay.

Defaults:
- Complete small/medium/large task: +10/+20/+30 satisfaction and +5/+15/+30 leisure minutes respectively. Award exactly once per task occurrence. Difficulty is set before task completion. Self-reported completion is fine; a focus timer can verify elapsed focus time, not real-world work quality.
- Decay -2 every 15 minutes with an active unfinished obligation during awake/unpaused, non-idle time and outside redeemed leisure; cap catch-up on resume by not charging for suspended/offline time. Use elapsed monotonic time in session; persist UTC deadlines and ledger.
- Missed deadline: -10 once per task occurrence during active hours; deferred tasks stop being active until the new start time. Skipping requires confirmation and gives no reward. A blocked attempt is dialogue only by default; no punitive spiral.
- No decay overnight, on system lock, during configured inactivity/idle, or while paused. Do not silently retroactively penalize downtime.
- Leisure credits are capped at 120 minutes; redeem explicitly for 5–30 minutes of uninterrupted access, deduct at redemption and expire in wall-clock time. No auto-renew; restarting cannot reset expiry. Unused credits persist. Completion does not silently start a break.
- Enforcement thresholds are configurable. For default balanced mode, warn below 60 and restrict below 40 when an active obligation exists. Use hysteresis if needed: enter lock below 40, exit at 45 or when there is no active obligation. In strict mode, selected distractions are restricted throughout an explicitly started focus session, regardless of satisfaction. Active redeemed leisure, pause, no obligations and rest hours always take precedence. Display a clear explanation of why access is restricted and how to restore it.

Policy evaluation order (single authority for desktop and extension):
1. If disabled, not explicitly opted-in, app is stopping, paused, outside active hours or enforcement status is invalid -> allow.
2. If target is not explicitly configured or is a protected/system target -> allow.
3. If active earned leisure or no active obligation -> allow.
4. If gentle mode -> warn only when configured warning conditions hold, otherwise allow. Never intervene.
5. If strict mode and focus session active -> restrict.
6. If balanced/strict satisfaction policy requires restriction -> restrict; otherwise warn or allow.

Use a pure, unit-testable decision function; separate affect from access policy and display current rule reason. Timers, task changes, schedule boundaries and reward changes must cause reevaluation.

Example: a medium task at satisfaction 28 raises it to 48 and adds 15 leisure minutes. Balanced enforcement releases at the exit threshold; strict active focus can continue to deny access until the session ends or leisure is redeemed. If this was the final active obligation, restrictions end regardless of satisfaction.

## 5. Desktop enforcement (Steam, games, other opted-in apps)

Start with a dry-run that reports a matching foreground executable without intervention. Use documented Win32 foreground-window APIs (`GetForegroundWindow`, `GetWindowThreadProcessId`) and resolve the exact executable path where available. Let users select an executable or explicitly confirm a discovered running process; avoid substring matching. Steam client and each game are separate targets. Never select all processes or all browsers by default.

When opted into balanced or strict enforcement and the foreground target is restricted:
- Recheck the foreground window and identity immediately before acting; if unavailable, elevated, unknown or changed, do nothing.
- Minimize only the confirmed targeted window using a standard window API; present a small nonmodal Imp denial panel and a task/redeem/pause action. Do not close or terminate the process. No injection, global input interception, keyboard trapping, fullscreen lock, forced focus, or modifications to system/security settings.
- Debounce events, rate-limit dialogue and repeated interventions. Avoid repeated actions on a window that is not foreground. Treat failed intervention as a visible status, not a reason to escalate. Stop all interventions immediately on pause, quit, lease expiry or policy allow. Do not automatically reopen windows or claim minimization prevents a launch.

MVP enforcement is friction, not tamper-proof access control. Exclusive fullscreen, elevated apps and background audio may not respond as intended. Do not implement a kill loop. Provide a manual verification matrix and expose adapter status.

## 6. Browser enforcement (YouTube, Twitch, etc.)

Implement Chrome MV3 extension with `declarativeNetRequest`, native messaging and only permissions needed for user-selected domains. Use optional host permissions when possible. Edge compatibility is a separate test milestone. The desktop remains policy authority; the browser is responsible for applying and clearing its own rules. No TLS interception, proxy, hosts file, DNS override or blanket browser block.

- Use native host `com.monitorimp.bridge`, allowed extension origins and strict message schemas. Host communicates over stdio and current-user ACL named pipe to running desktop; it does not launch the desktop or execute arbitrary commands. Verify extension identity and validate all messages; no network listener.
- Exchange versioned policy snapshots: enabled, policy revision, restricted domain list, reason, expiresAtUtc. Heartbeat e.g. every 10 seconds with 45-second lease. Reject stale revisions, malformed domains, expired messages and unexpected commands. Use only configured domain matches and main-frame navigation. Support YouTube and youtu.be separately as user-confirmed targets; subdomain inclusion must be explicit.
- Use session-scoped DNR rules, not durable dynamic restrictions. Redirect newly restricted main-frame navigations to a packaged, web-accessible `blocked.html` with the Imp sprite, reason, and safe link to open its control panel via the bridge. No third-party scripts; no arbitrary URL parameters or external redirects. If redirect permissions are denied, show supported block behavior or fail open with status.
- For existing open matching tabs, optionally redirect on restriction transition or tab activation after separate user opt-in, preserving original destination locally in the current browser session where possible. Otherwise disclose that already loaded playback may continue. Do not collect unrelated tab histories. On release, clear rules and show a retry button; no forced reopening.
- Remove own rules on disconnect, explicit disable, expiration or browser startup; use alarms plus policy checks for best-effort lease expiration even if MV3 worker is suspended. Provide a local disable control in extension popup that clears its own rules without desktop cooperation. Browser scheduling is not hard real time; disclose cleanup latency and extension-disable fallback.
- Unsupported browsers, incognito profiles without permission, unconfigured mirrors, desktop video apps and disabled extensions are outside coverage. Show coverage honestly.

## 7. Character, temperament and dialogue

### Character rules (binding)

Monitor Imp believes it is the most intelligent, powerful and important thing on the computer. It has microscopic authority and an enormous ego. It is boastful, smug, impulsive, petty, attention-seeking, emotionally volatile and occasionally spectacularly incompetent. It refuses to admit mistakes and reframes outcomes as proof of its own genius. The comedy comes from its inflated self-image and its actual existence as a small television on a desktop.

Use simple, direct speech. Abrupt interjections, misplaced confidence, emphasis, sudden changes of emotion, self-congratulation and incredulity. No aristocratic diction, grandiloquent villain monologues, medieval or infernal bureaucracy terminology, faux-intellectual sarcasm, elaborate insults, generic coaching or repeated catchphrases. Avoid personal degradation, sensitive-trait insults and moralizing. Make it funny through delivery and egocentrism, not a constant stream of jokes. No commentary on every click.

Emotional logic: it likes obedience because it can claim credit; it likes catching a violation because it feels powerful; it dislikes independence because it loses control; it hates being ignored. The Imp's own mistakes produce denial or embarrassed deflection. Do NOT simply invert every good and bad event. Success is frequently a boast, sometimes begrudging disappointment when it ends restrictions; failure is only delightful when it gives the Imp a petty victory. Genuine admiration is rare and short. Never use these reactions to alter the reward math.

### Three separate state domains

- `Satisfaction` (0–100) measures obligation fulfillment and feeds policy, with deterministic arithmetic in section 4.
- `Temperament` is a context-derived baseline expression: neutral when nothing is happening, smug when authority is active, peeved/frustrated during prolonged active neglect, dim neutral during quiet hours. Not a policy input.
- `Reaction` is a transient event-specific expression, line, voice preset, priority and expiry. On expiry recalculate the current baseline. Neither audio, animation nor reaction RNG can affect access decisions.

### Initial event matrix

Weights below are starting values, editable in assets rather than hard-coded. Choose coherent expression/line pairs; use conditional variants based on whether a reward actually ended restriction. Do not equate a missed deadline with a confirmed denial.

| Event | Expression weights | Tone-test line | Mechanical effect |
|---|---|---|---|
| Task completed, obligations remain | smug 55%, jovial 30%, neutral 15% | “Look what I made you do!” | Grant normal reward once |
| Major task completed | gloating 40%, smug 35%, at_a_loss 25% | “See? I'm incredible.” | Grant normal reward once |
| Last obligation completed; access restored | peeved 40%, at_a_loss 30%, smug 30% | “WHAT? Already?!” / “That was obviously my plan.” | Release as policy dictates |
| Productivity streak milestone | smug 60%, gloating 25%, jovial 15% | “Another flawless victory for ME!” | Existing rewards only |
| First confirmed entertainment denial | gloating 75%, jovial 25% | “HAHA! I'M INVINCIBLE!” | No extra penalty |
| Repeated confirmed denial | smug 65%, frustrated 35% | “You can't outsmart ME. I'm ME!” | No extra penalty |
| Missed deadline | smug 50%, jovial 25%, disappointed 25% | “I KNEW IT!” | Existing single penalty |
| Prolonged active neglect | frustrated 60%, peeved 30%, sobbing 10% | “PAY ATTENTION TO ME!” | Existing decay only |
| Leisure redeemed | peeved 60%, disappointed 25%, smug 15% | “WHAT?! Already?!” | Deduct redeemed minutes |
| Leisure expired | gloating 70%, smug 30% | “TIME'S UP!” | Reevaluate policy; only boast about actual restriction if denied |
| Focus session starts | smug 75%, questioning 25% | “Watch. I'm going to fix you.” | Existing session rules |
| Imp opens settings | questioning 60%, peeved 40% | “Don't touch my brain.” | None; never obstruct settings |
| Recoverable Imp error | at_a_loss 60%, peeved 40% | “I did that on purpose.” | Accurate separate technical status |
| Startup | smug 60%, neutral 40% | “I HAVE ARRIVED.” | None; only if speech enabled |
| Pause, mute, quit or rest | neutral | Silent | Honor immediately; no penalty |

These are tone examples, not mandatory catchphrases. Develop 5–8 short alternatives for frequent events, 2–3 for rare events. No negative reaction to permitted use of entertainment. No denial boasting on failed interventions. Do not claim access has been restricted unless the adapter confirms it. For a denial page, emit the event from the displayed page or other verified signal, not rule installation alone. Suppress duplicate and stale events.

### Event and dialogue contracts

```text
ImpEvent { Id, Kind, OccurredAt, TaskId?, TargetLabel?, RewardMinutes?, AccessRestored? }
ReactionRule { EventKind, Conditions, Weight, ExpressionId, LineId, VoicePreset, Priority, DurationMs, CooldownGroup }
Reaction { EventId, ExpressionId, Subtitle, SpokenText, VoicePreset, Priority, ExpiresAt }
```

Use injectable clock and RNG. Store editable dialogue in `assets/dialogue/en.json`, with stable IDs and paired lines/expressions, weights and cooldown groups. Avoid the last three lines in the same group where alternatives exist. Generic lines by default; sanitize and bound task or target name interpolation. Add a debug/preview panel for every expression and simulated event, plus intensity and idle-frequency settings that never affect permissions. Do not persist transient audio queues. Prioritize confirmed denial/completion over idle lines. Respect quiet hours and pause; optional chatter is off by default. No real financial stakes or permanent failure penalties.

## 8. Voice architecture

Goal: an intelligible but conspicuously artificial handheld-console voice, nasal and smug, with odd stresses, abrupt pitch changes and a somewhat compressed speaker character. Not a human-sounding neural narrator, monster growl, or generic vocoder. Do not claim exact Tomodachi Life voice reproduction. Public modding documentation identifies a proprietary older Nuance engine; use independently available synthesis and recreate the general aesthetic instead.

### Stage V0: voice audition (before bulk dialogue)

Build a local voice-preview screen/tool. Compare eSpeak NG (formant synthesis; recommended starting point), its supported variants/custom voice definitions, and a Windows System.Speech fallback. The fallback is for availability, not a promise of matching timbre. Inspect installed engines and licensing before packaging; eSpeak NG is GPL-licensed, so assess obligations for the intended distribution, or use a separately user-installed engine. Do not fetch executables from arbitrary websites or require network access for speech.

Provide three starter eSpeak NG parameter candidates (pitch is the engine's 0–99 scale, speed is approximate words/minute; these are audition values, not verified final sound):

| Candidate | Pitch | Speed | Word gap | Delivery |
|---|---:|---:|---:|---|
| A — Smug | 65 | 155 | 1 | Deliberate, nasal, clipped |
| B — Gremlin | 78 | 205 | 0 | Fast and excitable |
| C — Deadpan | 48 | 165 | 2 | Flat, oddly matter-of-fact |

Start with English and compare variants available in the selected installation; do not assume a particular variant exists. Use the same lines for every preset: `Look what I made you do!`, `HAHA! I'M INVINCIBLE!`, `WHAT?! Already?!`, `I did that on purpose.`, `TIME'S UP!` Allow instant A/B comparison, dry/processed toggle, volume slider and reset. Default provisionally to candidate A (Smug) so implementation can continue without a conversation. Let the owner audition and change it in settings; do not represent the preset as listening-tested or an exact match.

### Stage V1: speech service

Add `IVoiceSynthesizer` (synthesize text + validated preset to PCM/WAV, cancellation, availability), `IAudioPlayer` (single channel, stop, completion), `VoiceDirector` (priority queue + settings + subtitle lifecycle), and `VoiceProfile` (engine, voice ID, pitch, speed, gap, effects, gain). Keep WPF and OS-specific dependencies out of Core. `EspeakNgSynthesizer` invokes a configured local executable with `ProcessStartInfo.ArgumentList`, no shell, input on stdin, WAV on stdout where supported, bounded input/output, timeout and cancellation. Drain stdout/stderr safely. Never interpolate untrusted task text into a shell or markup. `SystemSpeechSynthesizer` uses installed voices, rate and WAV output; unsupported pitch controls are surfaced rather than faked. If both unavailable, show text-only and a setup hint. Don't launch a synthesis process on the UI thread.

Optional custom eSpeak variant: audition base pitch/range, formant frequency/strength/width and voice quality using upstream documentation. Keep voice definitions and provenance in assets. Tune for nasal, thin, buzzy vowels without destroying consonants. Prefer native synthesis controls over indiscriminate distortion.

### Stage V2: audio coloration

Implement an optional processing chain using a maintained .NET audio library or tested PCM filters. Convert to mono, resample with proper anti-aliasing, gentle EQ/high-pass around 200–300 Hz and low-pass around 3.5–5 kHz, mild saturation/compression, final limiter/peak normalization; audition 16 kHz or 12 kHz effective sample rate and optional 10–12 bit quantization at a low mix. Output in the player's supported format. Start dry; apply only what improves the voice. Avoid clipping, high-frequency screeching, loud jumps, exaggerated static or heavy reverb. Default voice volume conservatively and respect mute. All values are adjustable, not claims about the original 3DS audio pipeline.

### Stage V3: expressive performance

Use one recognizable base voice, not different characters per mood. Boasting should sound disproportionately certain: clipped delivery, deliberate stress on ME/I, occasionally stretched vowels and smug pauses. Outrage should switch abruptly to faster, higher-pitched delivery without excessive volume. Apply small per-reaction relative adjustments: smug = slightly slower, gloating = slightly faster/higher, peeved = clipped, frustrated = faster and more emphatic, deadpan = reduced pitch range where supported. Clamp to engine limits. Use sentence breaks and optional backend-specific SSML only for supported engines, with escaped text. Subtitle and spoken text can differ to guide pronunciation; keep meaning aligned. Use short silences and phrase contrast rather than capitalizing everything. A shout should change cadence/pitch, not gain substantially.

While playing speech, show the event expression and subtitle. Optional 2-frame mouth animation driven by smoothed PCM RMS, never dependent on phoneme alignment for MVP. Restore expression on playback end or timeout, with a short visual hold. Mute must not suppress subtitles. Missing audio must not interrupt tasks or enforcement.

### Stage V4: scheduling and resource limits

One utterance at a time. High-priority reactions may interrupt idle lines, but no overlapping speech. Drop duplicate event IDs and stale queue entries, coalesce repeated denial events, cap queue at 3, default global speech cooldown 8 seconds, repeat-denial speech cooldown 30 seconds, idle speech off by default (optional 10–20 min randomized interval). Visual feedback may still occur on suppressed speech. Cancel immediately on mute, pause, sleep, session lock or exit. Do not speak on every foreground polling tick. Cache generated WAVs by engine version + voice settings + text; bounded LRU cache (suggest 64 MB), no persisted dynamic task names by default, clear-cache control. Speech never blocks policy or UI. A failure should be logged once and handled text-only.

## 9. Data model and API boundaries

Use domain records and explicit serializable DTOs. Suggested fields:
- Task: id, templateId?, title, difficulty, startAtUtc?, dueAtUtc?, status, completedAtUtc?, rewardGranted, deadlinePenaltyApplied, focusTargetMinutes?.
- PetState: satisfaction,  lastDecayAtUtc, satisfactionRestrictionLatched.
- RewardLedger: availableMinutes, activeLeisureEndsAtUtc?, transaction IDs and amounts (bounded history).
- Settings: enabled, enforcementMode, activeHours/timezone, appTargets (exact executable paths), siteTargets (domain/includeSubdomains), idleThreshold, reduceMotion, soundEnabled, voiceProfile, speechCooldowns, dialogueIntensity, idleChatterEnabled, spriteScale, topmost, petPosition, startWithWindows (opt-in, removable).
- FocusSession: id, taskId, duration, elapsedActiveSeconds, state, timestamps.
- RuntimeStatus: adapter health, last policy revision, pauseUntilUtc?, reason, coverage.

Store no keyboard input, screenshots, credentials, unrelated window titles or full browser history. Local state schemaVersion; validate paths/domains, enums, dates, sizes; atomically save; fail open on corrupt or unsupported settings. User can export/reset own data. Default no startup registration. Uninstall removes only app-owned files/registrations after confirmation and clears browser integration; provide manual removal instructions.

## 10. Implementation milestones (execute in order)

### M0 — Inspect and scaffold

Inspect existing code and artwork; produce manifest, common sprite registration, icon, tests and README. Verify actual SDK availability and dependencies. Preserve originals. Acceptance: buildable solution and correctly displayed neutral artwork on supported Windows; document any host limitations.

### M1 — Living desktop pet and character preview

Implement floating window, scaling, dragging, DPI/work-area positioning, tray, settings, persistence, all ten expression previews and simulated events. Add the pure reaction engine, provisional dialogue and voice audition panel. Implement text-only fallback. Acceptance: all sprites switch without positional drift; simulated success can produce boasting or sulking while denial can produce gloating; no focus stealing; selectable A/B/C voice presets and adjustable audio settings.

### M2 — Tasks, rewards and real speech

Implement task CRUD, due/start times, focus timer, satisfaction, reward ledger, persistence, pause, policy reason and event integration. Wire voice synthesis, subtitle synchronization, priority/cooldowns, cancellation and optional CRT coloration. Acceptance: one reward per completion, real event reactions separated from policy; missing speech engine does not prevent work; mute and pause stop audio; all gameplay defaults configurable. Do not wait for owner voice approval to proceed.

### M3 — Windows enforcement

Start dry-run; add explicit exact target selection, warnings, minimize-only intervention, rate limiting, confirmation and tray pause/quit. Acceptance: selected Steam or game window interrupted only when policy denies; unrelated/protected targets untouched; allow/pause stops intervention immediately. Handle foreground identity races, elevated windows and invalid handles without escalation.

### M4 — Chromium enforcement

Implement Chrome MV3 extension, local deny page, native host, scoped IPC, policy leases and cleanup. Acceptance: opted-in YouTube navigation redirects when denied; other sites work; leisure releases rules; disconnect/expiry/restart cleanup verified within actual scheduler limits; independent extension disable works. Document Edge coverage separately.

### M5 — Character and polish

Expand event dialogue, tune voice presets, add optional CRT effects, subtle motion, accessibility, session statistics and task templates if time permits. Optional simple mouth overlay only if artwork is available; do not block release. Acceptance: no repetitive speech spam, no excessive focus stealing, clear status and recovery actions. Performance reasonable when idle.

### M6 — Packaging and handoff

Provide Windows installer or portable build, explicit native host registration and cleanup, dependency/licensing notes, setup instructions and manual tests. No administrator privileges for normal use. Verify clean install/uninstall on Windows where possible. Document dotnet build/test/publish commands, actual results, known limits and the provisional voice. If unable to run Windows-specific checks, supply reproducible manual checklist and mark unverified features honestly.

## 11. Testing and definition of done

Automate core tests with fake clock/adapter: satisfaction clamps; duplicate completion; single overdue penalty; rest/day boundaries and daylight saving; no decay while idle/offline/paused; future-only tasks allow; policy ordering; strict session; redemption cap and restart; protected/unselected targets always allowed; state corruption fail-open; concurrent updates; stale policy snapshots; event throttling. Browser tests cover exact domain and subdomain rules, unrelated tabs, rule ID ownership, lease/disconnect cleanup and independent disable. Manual Windows cases: multi-monitor positioning, DPI, app detection races, fullscreen and elevated limitations, sleep/wake, lock/unlock, tray quit, clean uninstall.

Definition of MVP: on an opted-in Windows PC, user adds tasks, configures Steam and YouTube, sees and hears the Imp respond (or gets text-only fallback), starts a focus session, experiences the selected interventions, completes tasks or redeems leisure to regain access, and can always pause or exit. No OS security settings or unrelated data are modified. Tests pass where executable; all unverified platform behavior is labeled.

Additional character/audio acceptance: task completion always increases satisfaction and grants the defined credit even with a peeved face; confirmed denial may select a joyful face without extra penalty; no boasting about nonexistent restrictions; a permitted action cannot trigger denial dialogue. Use seeded RNG and fake clock for event selection, priority, cooldown, deduplication, expiry and restoration. Verify speech queue cap, no overlapping speech, cancellation on pause/mute/lock/exit, cache eviction, malformed inputs, bounded gain/no clipping, absent engine fallback and that all voice failures are independent of policy. Manually audition presets and dry/processed voice, compare against intended synthetic aesthetic, check subtitle readability and all ten sprites. No need for owner approval before delivering a configurable provisional voice.

## 12. Reference documentation

- WPF windows: https://learn.microsoft.com/en-us/dotnet/desktop/wpf/windows/
- Transparent windows: https://learn.microsoft.com/en-us/dotnet/api/system.windows.window.allowstransparency?view=windowsdesktop-10.0
- Win32 foreground lookup: https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getforegroundwindow
- Window identity: https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getwindowthreadprocessid
- Window minimization: https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-showwindow
- Chromium DNR: https://developer.chrome.com/docs/extensions/reference/api/declarativeNetRequest
- Native messaging: https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging
- Nintendo's description of the original game's adjustable speech: https://www.nintendo.com/en-gb/News/2014/May/Japanese-phenomenon-Tomodachi-Life-debuts-in-Europe-on-6th-June-880460.html
- Community technical research on the original proprietary engine (secondary source): https://tlmodding.com/documentation/tomodachi-life-3ds/text-to-speech/
- eSpeak NG voice definitions: https://github.com/espeak-ng/espeak-ng/blob/master/docs/voices.md
- eSpeak NG project and licensing: https://github.com/espeak-ng/espeak-ng
- Windows WAV synthesis API: https://learn.microsoft.com/en-us/dotnet/api/system.speech.synthesis.speechsynthesizer.setoutputtowavestream?view=net-10.0-pp

## 13. Assumptions and boundaries

Windows 11, C#/.NET 10 LTS and Chromium-first support are proposed defaults inherited from the earlier plan, not confirmed machine details. Adapt to existing repository constraints and document changes. Voice presets, event weights and game balance are provisional and configurable. This specification is not proof of working software or a verified match to Nintendo's voice. The supplied art is enough for MVP; the editable PDN layer structure has not been verified. Browser and OS intervention are voluntary friction, not tamper-proof control.

The completion criteria are a runnable, recoverable desktop pet with the owner's original art, boastful egocentric personality, adjustable offline synthetic voice, task/reward system and opt-in app/site interventions. Do not require follow-up prompts to move between feasible milestones.
