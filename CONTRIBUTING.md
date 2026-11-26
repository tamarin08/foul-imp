# Working on Foul Imp

Foul Imp is a pet first. Keep routine interactions beside the pet. Preserve its original artwork and phosphor green, mahogany and smoky purple palette. Dialogue can be spiteful; task state, rewards and recovery controls must remain predictable.

Run from source with `python run.py`. Use a disposable `--profile .runtime/test-profile` for development. Run `python -m unittest discover -s tests -q`, then `python tools/check-desktop.py` for controller checks. The checks synthesize voice into memory without playing it. Avoid screen capture sessions unless needed; an earlier session showed a yellow border on the owner's desktop.

Build using `build/packaging-env/Scripts/python.exe tools/build-windows.py`, then run `tools/check-package.py` with that same Python. Packaging dependencies are pinned in `packaging/build-requirements.txt`. The shipped EXE includes Python/Tk and eSpeak NG; users need neither Python nor a speech-engine installation. Release output and local profiles are ignored by Git.

The Git repository is local. No remote or public release is configured. Source art belongs to its owner. Original synthesized sounds have their own CC0 dedication. The supplied cartoon recordings have separate non-commercial/provenance notices. Do not assume the entire repository has one license or is cleared for public distribution. See `docs/BUNDLED_VOICE.md` for bundled-engine provenance.
