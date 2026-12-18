# Qwen4-35B-A3B on an RTX 3070 Laptop (8 GB)

The engine changes and settings for one kind of computer: an NVIDIA RTX 30 card with 8 GB of VRAM and 64 GB of RAM.
Part of the speed comes from other contributors' branches, listed under [Credits](#credits).

## Results

Core i7-11800H, RTX 3070 Laptop 8 GB, 64 GB DDR4-3200, Windows 11, Qwen4-35B-A3B Q4_K_M with MTP drafts.
Tokens per second.

**Quasar 0.2.0**, 256K context, up to three requests at once:

| Test | Result |
| --- | ---: |
| One request: code | 88-100 |
| One request: prose, explanations, agent answers | 75-95 |
| Three requests, together | 87-88 |
| Three requests before the two groups of a window | 71 |
| After a prompt of 88K / 186K tokens | 82-89 / 78-88 |
| Reading that prompt | 2,040 / 1,900 |

**Before the fork was renamed**, one run per cell, 128K context, one request. "Strata" is version 0.1.78 as its setup
configured it, "fork" is the branch `rtx3070-laptop`:

| Prompt | Strata | Fork |
| --- | ---: | ---: |
| Code | 61.7 | 91.7 |
| Russian prose | 60.0 | 76.9 |
| Agent, about 12K tokens | 49.3 | 65.6 |
| After a prompt of 57,774 tokens | 45.0 | 62.6 |
| Reading that prompt | 1,017 | 1,382 |

Equal runs differ by up to about 8%, because the share of accepted drafts depends on the text. A hot laptop and long
everyday agent sessions are slower than these tests.

## Settings

Every engine change is off until its variable is set. They go into `"env"` of the model's file
`install\quasar-<model>.json`; all values are strings.

| Variable | Value | Effect | Source |
| --- | --- | --- | --- |
| `QUASAR_Q8_V70`, `QUASAR_MMVQ_IL_86Q`, `QUASAR_ATTN_PF`, `QUASAR_MOE_SH9`, `QUASAR_HC_Q8_UP32`, `QUASAR_UC_SWZ`, `QUASAR_I8_MMA` | `1` | Kernels for RTX 30 (sm_86), described by their author as bit-exact | NentoR |
| `QUASAR_NATIVE_DENSE_ARENA` | `1` | One allocation for the dense weights, which leaves more VRAM for experts | Zachary Blasczyk |
| `QUASAR_CUDA_STACK_BYTES` | `256` | A smaller CUDA stack, for the same purpose | Zachary Blasczyk |
| `QUASAR_KQ512_DIRECT` | `1` | AVX-512 expert rows for one and two tokens on any CPU with VNNI and VBMI, checked bit for bit before first use | Quasar |
| `QUASAR_HIGH_QOS` | `1` | Opts the engine out of Windows power throttling and restores normal priority | Quasar |
| `QUASAR_ROPE_TABLE_SKIP` | `1` | Leaves out a table of rotary positions that this model does not need, for more VRAM | Strata |
| `QUASAR_SPEC_COST` | `1` | Chooses the number of drafted tokens by the measured cost of a window | Strata |

Arguments that differ from the ones setup writes, in `"args"` of the same file:

```text
--vram-reserve-mib 200 --expert-cache-per-layer --mtp-q4 all --pcie-frac 0.1
--max-context 262144 --ple-io direct --lookup-max-t 12
--conversation-cache-mib 8192 --conversation-cache-slots 12 --conversation-spill-mib 0
--conversation-cache-min-free-mib 5120
```

- `--pcie-frac 0.1`: the automatic share is too high for this laptop. Shares of 0, 0.05 and 0.1 give the same speed,
  0.2 is slower.
- `--vram-reserve-mib 200` suits a card that does not drive the display. Keep 512 or more if it does.
- `--ple-io direct` reads the n-gram table from the SSD and frees about 13 GB of RAM. It needs a fast NVMe drive.
- `"undeclared_tool_calls": "call"` at the top level of the file helps clients that hide MCP tools behind a tool
  search.
- `"reasoning_loop_recovery": "close"` at the same level closes a reasoning that repeats whole passages.

### Several requests at once

`"parallel": 3` and `--batch-mtp`, and in `"env"`:

```text
QUASAR_KV_GROW=1                   QUASAR_BATCH_SPLIT=1
QUASAR_SLOT_KV_ELASTIC=1           QUASAR_BATCH_SLOT_RUNS=1
QUASAR_SLOT_SLIM=1                 QUASAR_BATCH_GDN_GROUPS=1
QUASAR_SLOT_KV_RESIDENT=4096       QUASAR_BATCH_LAYOUT_REUSE=4
QUASAR_ADAPT_FETCH_BATCH=1         QUASAR_BATCH_MTP_DRAFTS=3
QUASAR_PREFILL_CPU_SHARE_BATCH=1   QUASAR_BATCH_MTP_MIN_P=0.6
```

[docs/BATCHING.md](BATCHING.md) describes them.

After several requests the idle slots keep the conversations they served last, and their elastic K/V keeps the VRAM it
took from the expert cache. A request that ran alone afterwards decoded with fewer experts on the GPU: two idle slots of
about 200K tokens held about 320 of the 1,600 expert slots, and decoding fell from 55-65 to 34-39 tok/s. Now a lone
request releases every slot that has been idle for 30 seconds (`QUASAR_SLOT_RELEASE_IDLE_S`; 0 turns this off) and whose
K/V maps more than 32,768 cells (`QUASAR_SLOT_RELEASE_MIN_CELLS`): its K/V goes back to the expert cache once its
conversation is safe. Either the main sessions already hold it up to one of their checkpoints, or it is parked in the
conversation cache. That park may evict only conversations parked before the slot went idle; when it does not fit, the
slot keeps its conversation and is not tried again until it is used. A request that continues from a slot (a reply moved
back to one request, or that slot's next turn) releases nothing, nor does a slot that a prompt read or a co-read still
waits for. Parking 200K tokens takes 2-4.5 s; the next turn is then restored from the cache in well under a second
instead of being read again. The server is not told: its view of what each slot holds (`held_tokens` in `/metrics`) can
show a released slot as still holding its conversation.

## What did not help on this laptop

Measured and left out, so that nobody has to repeat it:

| Idea | Result |
| --- | --- |
| Copying predicted experts to VRAM ahead of their layer | Windows 2-6% longer with one or two copies a layer and 16-19% with three. The prediction is right for 75-85% of the copies, but 40-70% of those arrive after the layer has asked for them |
| Keeping 128 or 160 of the 256 draft-layer experts in VRAM | The same share of accepted drafts; 120 more slots for the main model changed the speed by less than 1% |
| `--spec-split` for one request | No difference over seven pairs of runs |
| All 16 threads for the experts | 10-23% slower than 7 workers on the 8 cores |
| `QUASAR_RTX30_Q4_EXACT=1`, Strata's own RTX 30 path (0.2.33) | One request about as fast; three requests 15-20% slower. Its fair packer (`QUASAR_RTX30_Q4_SERVE_FAIR`) gives each slot one draft a window, which turns off `QUASAR_BATCH_MTP_DRAFTS` and `QUASAR_BATCH_LAYOUT_REUSE`; the mode also replaces the `QUASAR_MMVQ_IL_86Q` tables and the `QUASAR_MOE_SH9` kernel. Not measured with the packer off |
| The UD-Q4_K_XL weights | 13% slower. The perplexity of a fixed text of 5,000 tokens is 6.14 instead of 6.17, less than the error of the measurement |

Since Strata 0.2.33, setup and `quasar update` replace a uniform expert profile with one calibrated on the original
Qwen4 routing. This model is a fine-tune and the measurements above were made with the uniform profile, so
`QUASAR_QWEN4_STRP_PROFILE=0` is set in the user environment here until the calibrated profile has been measured.

The n-gram table in Q8_0 instead of Q5_0 (`--ple-gguf`) costs no speed. The perplexity changes from 6.20 to 6.17, also
within the error; it is used here because its values are closer to the original weights.

## Build

Windows, the MSVC 14.44 build tools, CUDA 13.0, Ninja, from an x64 tools prompt:

```text
cmake -S engine -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DQUASAR_ENABLE_CUDA=ON -DQUASAR_PORTABLE=ON -DQUASAR_GEOMETRY=q4_lite -DQUASAR_BUILD_TESTS=OFF -DCMAKE_CUDA_ARCHITECTURES=86-real
cmake --build build --target quasar
```

`86-real` builds for RTX 30 only. Other cards need their own architecture here and have not been tested.

## Install

Quasar has no ready packages yet, so its own setup cannot download an engine. The steps below start from an installation
of [Strata](https://github.com/Niko1221/Strata).

1. Prepare the model with the setup of Strata, and stop the model.
2. Create an engine folder with the built `quasar.exe`. Copy into it, from
   `components\shapes\q4_lite\engine\<version>-windows-x86_64-cuda-cuda13` of the installation, the NVIDIA and Microsoft
   libraries and, for pictures, `strata-vision.exe` under the name `quasar-vision.exe`.
3. Take the server of this branch: `git archive quasar terminal` unpacked into a folder of its own. The server of Strata
   does not pass its settings on under the names that `quasar.exe` reads.
4. Copy the model's configuration file from `install`. In the copy, set `"exe"` to the new `quasar.exe`, `"exe"`
   inside `"vision"` to `quasar-vision.exe` and `"cwd"` to the unpacked `terminal`, and add the settings above.
5. Start the server with the Python of the installation:

```text
python terminal\serve\server.py --engine quasar --config <copied file> --port 8091 --lazy --idle-unload 900
```

For model files of your own, `launch` replaces steps 4 and 5. Run it in the unpacked `terminal` folder; it prepares that model
and starts it:

```text
python quasar.py launch --model-path <folder> --engine-path <engine folder>\quasar.exe --custom-label "My model" --context 256k --vision on --port 8091 --no-tui
```

It writes the standard settings, not the ones listed above.

`STRATA_...` settings in the configuration file or in the environment count under their new names, except those that name
folders, files or download addresses. The installation of Strata stays as it was; to go back, start it again.

## Credits

- [Niko1221](https://github.com/Niko1221/Strata) and the Strata contributors: the engine Quasar is based on.
- [NentoR](https://github.com/nentor): the sm_86 kernels, [pull request 8778](https://github.com/Niko1221/Strata/pull/8778).
- [Zachary Blasczyk](https://github.com/zacharyblasczyk): the dense arena and the CUDA stack setting.

Quasar is under the MIT license, as Strata.
