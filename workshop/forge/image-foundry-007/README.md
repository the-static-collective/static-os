# Static OS 007 — IMAGE FOUNDRY / slow work

A native CPU diffusion instrument joined to the existing Foundry and Apphouse. The source acquisition, engine admission, model enrollment, job queue and finished work are separate. Nothing is downloaded at runtime, installed automatically, or published.

## Custody and source

The exact engine source pin, recursive **required CPU dependency** (GGML) and optional disabled submodule coordinates are in engine-model-lock.json. Other submodules are recorded but not required for this CLI configuration. Stable-diffusion.cpp and GGML are MIT; the separately identified SD 1.5 model is CreativeML OpenRAIL-M, as listed in its pinned model card. The model file is the exact 4,265,146,304-byte EMA-only safetensors checkpoint. Do not distribute it with the OS, source, binary or work copy. The lock retains the immutable HTTPS download coordinate and upstream SHA-256, and enrollment rechecks all bytes. The loader never fetches the model.

Build with build-engine.sh in a new local source folder. The Linux proof uses a CPU-only Release GGML backend, AVX/AVX2/FMA/F16C/SSE4.2/BMI2, OpenMP and linked platform libraries. The application/library orchestration and CLI use a separate O1 build configuration to reduce compiler memory and time pressure without modifying upstream source; GGML numerical kernels retain Release O3. GPU, RPC, TLS downloads, WebP and WebM are disabled. The native binary's digest and dependencies are a distinct review record; a different compiler output is a new candidate, not automatic authority. This is not a Windows, ARM or universal executable.

The exact existing native Capillary lookup discovers the existing local GHoT worker; it does not treat the external engine as a source-owned Static Collective executable. The native GHoT reference node's opt-in external adapter submits typed queue data only, with no execution or publishing authority. Engine custody is an additive, ToolShed-style checked content object and explicit activation, separate from the unchanged native ToolShed room registrations. Its exact artifact must be reviewed and checked before activation.

## Run locally

Open the Image Foundry under HOME or Apphouse. It has separate doors to verify the checked CPU binary and local model, prepare/admit the engine, queue a private prompt, choose Run and cancel a pending/running request. The UI starts one explicit local worker, which may outlive the browser tab. No automatic replay of a job whose worker disappeared; review it as HOLD_UNKNOWN and make a new explicit job if appropriate. No background download or remote inference. It is Linux-specific for actual execution (resource limits, flock, Linux libseccomp). The worker explicitly denies socket creation and connection through libseccomp, enforces a monitored resident-memory ceiling and wall-time budget, maximum address space, CPU time and output-file size, and records exact kernel child peak RSS and user/system CPU time. A fixed binary invocation accepts only bounded prompt, seed, dimensions 128–512 (multiples of 64), steps 1–24, threads 1–8, and the exact approved model ID. CPU, Q8_0 runtime weights and Euler ancestral sampling are explicit. The weight file is rehashed before every attempt. Job preflight time is measured separately from native process wall time.

CLI examples:

    python3 cli.py --home /absolute/private/image-home engine-prepare /absolute/path/sd-cli --confirm
    python3 cli.py --home /absolute/private/image-home engine-activate BUILD_ID --confirm
    python3 cli.py --home /absolute/private/image-home model-enroll /absolute/local/v1-5-pruned-emaonly.safetensors --confirm
    python3 cli.py --home /absolute/private/image-home submit --prompt "A little storybook cottage" --seed 42 --width 256 --height 256 --steps 6 --confirm
    python3 cli.py --home /absolute/private/image-home run JOB_ID --confirm

The first run requires Python + Pillow and Linux libseccomp; the reviewed CPU executable and local model file are separate. No cloud inference, GPU, original photograph, or generated-code execution happens.

## Save / return

Save a witnessed result using Save work copy or cli.py save. The ZIP contains only the PNG, typed parameters, native receipt and manifest. It excludes weights, executable, launcher pointers, private GHoT receipts and identities. Restore verifies both payload digests and the independent PNG witness in a new private destination; it can view the same exact bytes without the model or executable. It does not claim authentication of an arbitrary imported receipt or stochastic regeneration equality across machines. Only local native execution is evidence of this particular experimental result.

First Light receives generated material in an explicitly separate **generated materials** desk and private Static Memory Home namespace, first-light-generated-007. The original Photo Quarry scan and first-light-041 photography room remain unchanged. No image is relabeled as an original photograph; there is no publication authority. A returned generated preview can be used as a creative source later.

The 007 offline platform overlay adds a normal HOME Make an image door and Apphouse image desk card on the exact stopped 006 parent. It only copies reviewed platform source, never engine or weights. No new ISO. The separate proof-init/guest proof is restricted to a fresh disposable QEMU image with the explicit proof flag and serial. Do not execute it on a physical disk.

## Checks

test_queue.py exercises typed validation, queued cancellation, missing engine, ambiguous interrupted outcomes and actual socket-deny control. real-controls.py uses the real compiled CPU engine and verified local model to check missing model, altered same-size weights, explicit running cancellation and resource exhaustion, plus modified output. guest-proof.py exercises actual restored image bytes on a fresh offline installed HOME disk from a synthetic work package, separate generated memory and unchanged native ToolShed First Light room. The proof receipt distinguishes observed successes, holds and untested boundaries.
