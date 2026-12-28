# STATIC OS 008 — THE RECORDING ROOM

The music sibling to First Light and Image Foundry. Keep the instrument, its model weights, and the actual session separate.

## Three doors

- **PLAY**: type an original symbolic phrase or choose a 48 kHz PCM16 stereo/mono WAV (up to 60 seconds). Retain source score or recording bytes; the symbolic voice uses a tiny deterministic additive pluck for auditioning. It is not ACE-Step. The first witness is a synthetic authored score, **not** an actual human recording.
- **DREAM**: the exact local ACE-Step.cpp planner and audio decoder run as independent bounded processes. Native GHoT queues a typed request through its explicit opt-in external adapter. Capillary resolves the existing held worker source without conferring execution authority. Explicit run checks engine/model custody. No cloud, GPU, arbitrary shell, automatic download or remote dispatch. Plan output is data: exact seed, text-to-music selectors, instrumental lyrics, models, and bounded codes are kept with the wave. Unknown/interruptions remain held; cancellation and stale job reconciliation are explicit. One local worker at a time.
- **WEAVE**: choose a completed dream and an independent score or recording, arrange with gain, mute, offset. Save a new private revision; re-open existing versions. A session work-copy ZIP contains WAV stems, mix, editable score JSON, native MIDI if supplied, original request/plan, receipts, and manifest; no model or executable. Return verifies all source hashes, verifies symbolic score-to-stem, binds native dream witness, and independently regenerates the arrangement. It does not authenticate an arbitrary imported provenance claim or guarantee regeneration across hardware. Keep prior versions to retain their exact original receipts.

## Source

ACE-Step.cpp exact pin dea01b490beb0a58dfd6d4b8d37bfb8392236176, recursive required GGML fork pin 9b044a1dabb929ba14444fab3fdff5ddebe067ee. Exact checked binaries and linked libraries in engine-lock.json. Linux x86_64 AVX2/FMA/F16C, CPU-only, 4 observed compute threads, static GGML, no GPU, RPC, or BLAS. Application and CLI orchestration -O1; GGML retains Release -O3. Model metadata/revision and per-file SHA-256/size in model-lock.json; 0.6B planner Q8, text encoder Q8, turbo Q4_K_M and VAE BF16. Total 3,277,122,816 bytes. These model files are never bundled. The repository model card declares MIT; maintain upstream component notices separately. No inference distribution or model redistribution is authorized.

Make a new engine candidate with `sh build-engine.sh NEW-DIRECTORY`. Dependencies: git, GCC/compatible C++, CMake, Ninja, Python 3 + Pillow (inherited Foundry worker module), libseccomp2 for Linux worker isolation. Rebuilt binary hashes must match the checked bytes or undergo separate review. Download model files from the immutable revision URLs in the lock, into a separate directory containing exactly those four GGUFs, and verify digests. No runtime model fetch.

The plug-in checkpoint is deliberately local: enroll through the desk or:
```
python3 cli.py --home /absolute/private/recording enroll /absolute/local/build /absolute/local/models --confirm
python3 web.py --home /absolute/private/recording
```
The browser uses a loopback-only service, per-process key and origin checks. The source-only overlay adds a normal HOME **Make music** doorway and Apphouse card to the exact 007 staged root; no engine, weight or prior user-data change. Do not apply to a running OS.

Native donor manifest pins the actual metaCARP compiler, Haunted Phonography (score/observations/mutation/performance/MIDI/receipt), Static Live intake and Band Runtime event projection/store. The first specimen runs metaCARP on an original named phrase, realizes local audio with deterministic synthesis, renders the native Phonography MIDI, then uses native Phonography to propose a separate answer (muted in the original mix). Static Live verifies the actual Phonography performance/receipt crossing. Band Runtime natively replays two admitted contributions and the mix record; synthetic participants are not real people. No replacement of existing Phonography/Static Live/Toaster apps. Native donor files ship in this small source kit; Git-only users can recover exact source bytes from native-donors.json. The live first desk supports user-specified score / PCM WAV / native dream, not all donor features or multitrack hardware capture.

## Acceptance

- Actual native CPU generation and separate LM/synth measurements.
- Original symbolic contribution, native Phonography answer, editable scores/MIDI, explicit arrangement and actual playable stereo WAV.
- Independent session re-render, changed arrangement retained as child, prior unchanged.
- Native Band event replay, native Static Live intake, metaCARP named instrument, checked source pins.
- Missing custody, altered same-size model, native RSS limit, native running cancel, missing worker HOLD, socket denial, rehashed altered mix and score-to-stem mismatch, unsafe archive controls.
- Fresh disposable HOME installation with no external NIC, model or inference binary. Restore exact WAV and scores; use the normal browser desk.
- Machine proof is not human listening, artist quality, live physical microphone capture, cross-hardware deterministic neural generation, or production DAW latency.

Start with Morning Carp. Try listening to the raw dream and then the mix, move or mute the original phrase, and save a new arrangement. The source and model are optional for listening, arranging, and returning to finished work.
