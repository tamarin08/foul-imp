# Foul Imp: character and sound direction

The requested direction is cheesy theatrical evil with deliberate execution. The Imp is a hateable little television with an ego far beyond its authority. He wants credit, attention and the pleasure of a petty victory. When his authority ends, he reacts as if his entire regime has suffered a personal bereavement.

When the Imp speaks or comments during a game, he refers to himself in the first person. Use I, me, my or mine, including in jokes about his body, rank or reputation.

## Dialogue delivered

The bank introduced in v0.2 has 156 original lines in 14 event groups. Each line has a stable ID, an existing expression, a weight and an event cooldown. Frequent events have 10–16 alternatives, rare events have eight, and the three squish temperaments each have twelve. The last three lines are avoided when alternatives are available. Version 0.2.1 applies independent preview history in Character Lab and offers an explicit Speak this line action, so authoring/audition does not disturb live reaction priorities or cooldowns.

Version 0.3 adds 32 arcade lines across invitations, game starts, user victories and Imp victories, for **188 lines in 18 groups**. The arcade lines are now maintained in the shared dialogue file. The Imp mourns his reputation when beaten and becomes insufferable when he wins. The original CRT artwork now flutters slightly during voice playback (or dialogue display with speech off); a shared animation timer also handles squish recovery, boasting and sulking. Idle preening/inspection and stationary dozing make him feel present without opening windows or changing task rewards. Reduce Motion suppresses transformations.

Version 0.4 adds eight reactions to draws, for **196 lines in 19 groups**. Rock / Paper / Scissors and Snake: Graveyard Duel join the arcade as direct versus games. A tied snake round now earns a complaint rather than a false victory speech. The existing dial stinger accompanies draws; no extra graphics or downloaded sounds were introduced.

The comic targets are dead deadlines, the gremlin's anatomy, inflated management authority, absurd funerals for tasks, fragile pride and stolen credit. His fictional cruelty is specific and petty. Lines remain short enough to read and speak; the subtitle hold scales with length. Speech settings, rest, mute and pause retain their normal behavior. The actual task penalties and recovery controls remain plain and factual.

Examples:

- Completion: “Another task buried. Put my name on the headstone.”
- Last obligation: “My little dictatorship died doing what it loved: inconveniencing you.”
- Confirmed denial: “Witness my victory. It is small, reversible, and going straight to my head.”
- Deadline: “The deadline is dead. I have already ordered refreshments for the wake.”
- Proud squish: “My organs are decorative. My spite is load-bearing.”
- Outraged squish: “You can't squeeze the evil out! It's factory-installed!”

Squish dialogue uses the current satisfaction context to choose proud, peeved or outraged presentation. It does not change satisfaction or make an access-policy decision. Denial lines and their sound cue still require a confirmed intervention. A simulated denial in Character Lab remains explicitly labelled as a preview.

`assets/dialogue/en.json` is the runtime source bank. `tools/write-dialogue.py` applies the reviewed lines from `Foul Imp British Dialogue.txt` and is not automatically run at startup or build, so it does not overwrite later manual JSON edits. Rebuild the EXE after changing its embedded dialogue assets.

## Sound set delivered

| Cue | Direction |
| --- | --- |
| Power on | Soft CRT rise, relay tick, bell-like phosphor ignition |
| Completion | Absurdly self-important miniature brass fanfare |
| Last obligation completed | Descending, grudging brass deflation |
| Confirmed denial | Tiny organ-villain sting with a short downward chirp |
| Squish | Rubber sweep and a small glassy rebound |
| Focus start | Relay click and an ominous low organ interval |
| Focus finished | Compact bell/gong confirmation |
| Leisure redeemed | Disappointed falling brass |
| Leisure expired | Three restrained descending clock notes |
| Missed deadline | Low, dissonant miniature funeral cue |
| Error | Short two-tone mechanical stumble |
| Dial | Filtered click with a brief glassy overtone |

All twelve masters are original procedural 48 kHz stereo 16-bit PCM, shorter than one second. Soft envelopes, DC removal, controlled partials and a master peak below -6 dBFS prevent abrupt clicks and uncontrolled level jumps. The player attenuates the master; it does not boost or clip it. Default SFX volume is 25%, independent of speech volume. A stinger precedes its utterance using a preparation/playback-duration signal, and effects duck when another utterance is active. A bounded fallback keeps missing effects from stalling speech. Pause/stop releases the wait and invalidates stale work. There is one output slot and repeated squishes are throttled. Zeroing either volume slider cancels that channel immediately.

The WAVs are dedicated under CC0 1.0 Universal in `assets/audio/LICENSE.txt`. No proprietary game audio, third-party samples or downloaded music were used. The reproducible synthesis source is `tools/make-sfx.py`; the manifest contains source provenance, SHA-256 hashes, durations and measured peaks. This sound license does not change ownership of the user's artwork or the licensing of installed Windows/eSpeak voices.

Automated checks validate file formats, peak limits, silent endpoints, gain attenuation, cancellation while preparing an effect, and delayed-speech cancellation. Windows sound-device playback and the final timbre still benefit from owner audition through Settings. These are an authored first sound set, not a claim of listening approval.

## Author direction — December 2026

The owner wants the character-comedy edge of Always Sunny: selfish, nasty, delusional behavior rather than generic internet snark or repeatedly announcing evil. The owner will provide dialogue examples later. Defer further dialogue rewrites until those examples arrive; prioritize pet behavior, voice and convenience. This is a design reference, not permission to imitate scripts or change gameplay penalties.
