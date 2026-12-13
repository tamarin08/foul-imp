# Foul Imp Ultimate Rework Plan Doc

**Design proposal · December 2026 · baseline 0.29.1**

A small, vain television has moved in. Its owner should be able to set an alarm before it finishes introducing itself. Keep the handmade artwork. Give the equipment around it the care of an early iPhone music app and the materials of a 1970s portable telly. Retire the Valve styling.

## 1 · What to fix first

These are source observations. The click counts below are targets for usability tests.

| Where | Current friction or surprise | Decision |
|---|---|---|
| app.py, adoption_ui.py | Dial practice opens a live menu. Quit can catch the next click. The flame lesson clears the line before the user can stop it. | Separate practice from commands. Demonstrate a real interruption first. |
| Tray, dial, Settings, Calendar | Name and tutorial share an entry. Replay arrival and a separate Calendar tour compete with it. | One introduction per pet. Rename in Control. A small illustrated controls key replaces replay. |
| Pet, Home, calendar_ui.py | Quick task, task dialogue and calendar forms have different capabilities. | One composer with multiple entry points. Retire the duplicate forms after migration. |
| CalendarStore and core.Engine | Separate task and repeat paths can disagree. A repeat advances on completion. | One event ID, one occurrence ID per date, one writer. Generate the next date even when yesterday was missed. |
| Calendar | Bare 5 can resolve to 05:00. Search can clear a draft. A checkbox labelled Vital actually completes an item. | Preview the time, keep drafts by date, separate priority from Done. |
| Right click and Control | Mute and Unmute appear together. Voice and master toggles compete. | One context-aware Mute/Unmute. Keep independent levels in Sound. |
| Control | Character lab and configuration compete with everyday tasks. | Move previews to developer builds. Keep app groups and exceptions together under Focus. |
| Website | Release information can drift from the installer. Help is hard to scan. | One release source, an obvious Windows link and illustrated answers near the top. |

[W3C cognitive accessibility guidance](https://www.w3.org/WAI/WCAG2/supplemental/objectives/o1-understandable/) supports familiar placements and recognisable controls. [Todoist's date entry](https://www.todoist.com/help/todoist/features/schedule-a-date-and-time-for-your-todoist-tasks-q7VobO) suggests showing what was recognised before committing. [Apple's 2011 GarageBand](https://www.apple.com/newsroom/2011/11/01GarageBand-Now-Available-for-iPhone-and-iPod-touch-Users/) makes the instrument itself playable. Apply that principle to the pet. A picture of a knob should do something.

## 2 · Material study

[Open the Sony Trinitron photograph](docs/design-references/Trinitron_KV-1320UB_front.jpg) · [The Science Museum UK, CC BY 4.0](https://commons.wikimedia.org/wiki/File:Trinitron_KV-1320UB_front.jpg) · [licence](https://creativecommons.org/licenses/by/4.0/)

[Open the amSynth screenshot](docs/design-references/Amsynth.png) · [Nick Dowell, GPL v2 or later, source and rights](https://commons.wikimedia.org/wiki/File:Amsynth.png)

These are unmodified study copies. Keep them out of the installer and public site. Borrow the TV's proportions and separation between glass and controls. Study the synthesiser's repeated knobs and printed labels for alignment. Avoid its density in Calendar.

| Surface | Recipe | Purpose |
|---|---|---|
| Cabinet | Mahogany #542C24, faint horizontal grain, slim satin metal lip | One perimeter per window. Never behind small text. |
| Glass | Ink #111B19, cream #FFF1D4, subtle inset shadow | All reading surfaces. Keep glare and scanlines off type. |
| Keys | Warm ivory face, dark lettering, 6 px radius, 2 px lower edge | Press sinks 1 px. Keyboard focus has a visible ring. |
| Signal | Phosphor #ADFFBD, smoky violet #C9A6ED, amber #FFC074 | Green confirms, violet marks the pet or focus, amber plus a label warns. |
| Lettering | Rounded heavy display face for the masthead, Segoe UI 17 px body, 15 px minimum labels at 100% | Upright tabular times. No italic instructions or decorative body fonts. |

Use one light source from above. Remove tiled flames, nested outlines, oversized mascot headers and novelty cursors outside the three interactive zones. Place a trace of violet light under the casing when the Imp speaks. Keep his original uneven edges and expressions. No other character artwork is needed.

## 3 · Set the alarm from the desktop

**Target** — click the brown panel once, type “Call surgery tomorrow at 2:30 pm”, press Enter. Today and Tomorrow are already visible. The input already has focus. Show “Tomorrow · 2:30 pm · Alarm on” as the user types. Save immediately with Undo. No modal confirmation for ordinary tasks.

    IMP CALENDAR                         Find a date or task   Ctrl+F
    [ Add a task or alarm…                                     ] Add
    [Today] [Time] [Repeat] [Reminder] [Priority]
    TODAY · SAT 12                        TOMORROW · SUN 13
    □  9:00 am   Collect parcel           □  2:30 pm   Call surgery    🔔
    □  Anytime   Post letter                 5:00 pm   Deadline
    ---------------------------------------------------------------
    Today & Tomorrow                                   Year planner

- The second line is a live preview and a set of editable options. Type “before 5 pm” for a deadline. Keep the alarm, deadline and any enforcement time distinct. Offer 5 am / 5 pm for an ambiguous hour. Let users undo date recognition inside a title.
- Clicking empty space in Tomorrow targets that column. Clicking a row edits it inline. Only the checkbox completes it. Provide keyboard equivalents and preserve draft, focus and scroll when searching.
- Repeat offers daily, weekdays, named days and custom intervals. Show the next three dates. Editing asks “This one” or “This and future”. Test missed days, DST, month ends and duplicate notifications.
- Year planner shows twelve months, with an agenda beside the selected date. Enter uses the same composer. ICS import previews additions and conflicts. Match by source, UID and recurrence ID. Preserve local edits and unrelated items. Leave school links blank by default.
- Ultra Vital stays opt-in. Preview the exact warning and interruption times. Use an app-owned focus screen with Done, Snooze and an emergency exit. Never disable Windows controls. A practice task cannot trigger enforcement.
- Open in front on request, then behave like a normal window. Paint cached dates before reading feeds or starting speech. Measure first usable keystroke on clean and warm starts. Target under 1 s cold and 250 ms warm.

## 4 · Arrival and Control

The tutorial is a small desktop incident. No Next buttons. Let experienced users skip once, and keep the controls key available afterwards.

1. **Arrival.** A thin green line swells into a picture. The cabinet lands, overshoots and settles. A printed name tag slides out. Generate the voice and name together. Accept on interaction. Rename later without changing the voice.
2. **Interrupt him.** “I shall begin with my childhood. There were six of us in the showroom. I was the only one facing the street…” After one second the flames brighten. A stationary pointer says “Click the flames to stop me”. Keep talking in short clauses, then pause if ignored. With speech off, captions still advance.
3. **Make the silence count.** A flame click cancels queued audio, captions, animation and the active event immediately. Hold a speechless face for half a second. Preserve mood. Ignore stray clicks outside the target during practice, close any popup first, consume press and release, and require a fresh press for the next action. Test the flame gaps, double clicks and right clicks. Never expose Quit underneath.
4. **Touch.** Squish the screen. He compresses and indignantly springs back. Show one corner handle on hover. Resizing changes his face live. Release gives a speed- and distance-sensitive bounce. These discoveries stay optional.
5. **Calendar.** Light the brown panel. “Click here for Calendar.” Focus the real composer with a faint example. Let the user create a real reminder or press Enter on an explicitly labelled temporary example. Remove practice data automatically. No separate tour.
6. **Control.** Highlight the dial. Open Control directly. Point to “Abandon Imp” with the caption “Resets the app and starts a new Imp. Your old profile is archived.” Disable that action during the lesson. In normal use, preview what survives and require confirmation. Right click reveals volume and transparency on demand.

Persist each completed step by pet ID. Resume after a crash. Updates never restart arrival. Reduced motion uses still poses and highlights. Muting never stalls progression. Keep Control to Pet, Sound and Focus, with startup and reset under Pet. Keep Quit separate from destructive reset.

## 5 · Website — a haunted mail-order catalogue

A 1970s television advert preserved on an early shareware site. A horned television favicon, embossed wordmark, cream paper, burgundy price strips and glossy download key. One brief phosphor warm-up on load. No autoplay audio, flashing loops, channel button, ghost or floating sprite. Use the actual pet only in context inside product captures.

1. **Header** — Foul Imp · How it works · Help · GitHub · Download. On mobile keep Download visible.
2. **First screen** — “A desktop pet with access to your diary.” Follow immediately with “Set reminders, plan tomorrow and block distractions on Windows.” Show a legible real calendar crop alongside [Download Foul Imp for Windows](https://github.com/tamarin08/foul-imp/releases/latest/download/Foul-Imp.exe). Display verified version, file size, supported Windows versions and release notes.
3. **See it work** — a user-played, captioned 12-second desktop demo. Open panel, type alarm, interrupt speech. Supply a still alternative. Show a larger calendar screenshot below.
4. **Owner’s manual** — illustrated hit zones and direct links for mute, startup, recurring alarms, importing, privacy, focus recovery, uninstall and reset. Explain local storage and optional network features accurately.
5. **Footer** — [releases](https://github.com/tamarin08/foul-imp/releases), issues, licence and source. Link [the website](https://tamarin08.github.io/foul-imp/) from GitHub About and the README opening. Use a descriptive page title, canonical URL, social preview and crawlable text. Keep direct download working without JavaScript.

Build release metadata from the published asset. Check redirects and filename on release. Test 360 px mobile, keyboard navigation, reduced motion, 200% zoom and a first-time visitor finding Download within five seconds.

## 6 · Character direction

He believes the household revolves around him. He needs company and considers this embarrassing. He speaks ordinary British English in the first person. No swearing, censored swearing, knowing punchlines or claims of being evil. Let a tiny physical grievance carry a disproportionate emotional weight. Give a useful reminder first and allow silence afterwards. Keep scripted speech distinct from user-entered titles. Use [British Kokoro speakers](https://k2-fsa.github.io/sherpa/onnx/tts/all/Chinese-English/kokoro-multi-lang-v1_0.html) and audition short lines against the bundled synthesiser.

## 7 · Delivery gates

1. Guard tutorial input and fix cancellation. Verify no accidental exit in 50 rapid transitions. Test mute, restart and skip.
2. Prototype one working Calendar window. Time five first-time users setting an alarm and a weekday repeat without coaching. Target four of five succeeding within 15 and 30 seconds respectively.
3. Back up profiles. Compare old and new occurrences in a dry run before switching writers. Verify existing tasks survive rollback. Test duplicate imports and offline startup.
4. Apply the shared material system to Control and the website after the workflow passes. Capture the finished interface for the site. Check 100–200% Windows scaling, contrast, long titles and focus order.
5. Review dialogue aloud, rebuild, smoke-test a clean install and an upgrade, then refresh release links. Keep the installer and site unchanged until release approval.
