# Qwen4-35B-A3B on an RTX 3070 Laptop (8 GB)

This branch collects engine changes and settings for one kind of computer: an NVIDIA RTX 30 card with 8 GB of VRAM
and 64 GB of RAM. It is based on Quasar's engine 0.1.78. Most of the speed comes from other contributors' branches,
listed under [Credits](#credits); they are kept here as their own commits.

It is an unofficial build. Please report problems with it in this fork, not to the Quasar project.

## Results

Core i7-11800H, RTX 3070 Laptop 8 GB, 64 GB DDR4-3200, Windows 11. Qwen4-35B-A3B Q4_K_M with MTP drafts,
temperature 1, 128K context. "Before" is Quasar 0.1.78 as its setup configured it. One run per cell, tokens per second.

| Prompt | Before | This branch |
| --- | ---: | ---: |
| Code | 61.7 | 91.7 |
| Russian prose | 60.0 | 76.9 |
| Agent, about 12K tokens | 49.3 | 65.6 |
| After a prompt of 57,774 tokens | 45.0 | 62.6 |
| Reading that prompt | 1,017 | 1,382 |

Later runs with a 256K context, `--ple-io direct` and a higher power mode: 82 to 95 on short prompts, 74 to 85 after
prompts of 44K to 50K tokens, and about 2,000 to 2,170 for reading them. Expect a few percent of difference between
equal runs, and lower figures on a hot laptop. Long everyday agent sessions are slower than these tests.

## Settings

Every engine change is off until its variable is set. They go into `"env"` of the model's file
`install\quasar-<model>.json`; all values are strings.

| Variable | Value | Effect | Source |
| --- | --- | --- | --- |
| `QUASAR_Q8_V70`, `QUASAR_MMVQ_IL_86Q`, `QUASAR_ATTN_PF`, `QUASAR_MOE_SH9`, `QUASAR_HC_Q8_UP32`, `QUASAR_UC_SWZ`, `QUASAR_I8_MMA` | `1` | Kernels for RTX 30 (sm_86), described by their author as bit-exact | NentoR |
| `QUASAR_NATIVE_DENSE_ARENA` | `1` | One allocation for the dense weights, which leaves more VRAM for experts | Zachary Blasczyk |
| `QUASAR_CUDA_STACK_BYTES` | `256` | A smaller CUDA stack, for the same purpose | Zachary Blasczyk |
| `QUASAR_KQ512_DIRECT` | `1` | AVX-512 expert rows for one and two tokens on any CPU with VNNI and VBMI, checked bit for bit before first use | this fork |
| `QUASAR_HIGH_QOS` | `1` | Opts the engine out of Windows power throttling and restores normal priority | this fork |

Arguments that differ from the ones setup writes, in `"args"` of the same file:

```text
--vram-reserve-mib 200 --expert-cache-per-layer --mtp-q4 all --pcie-frac 0.1
--max-context 262144 --ple-io direct
--conversation-cache-mib 8192 --conversation-cache-slots 12 --conversation-spill-mib 0
--conversation-cache-min-free-mib 5120
```

- `--pcie-frac 0.1` gave the largest gain: the automatic share was too high for this laptop.
- `--vram-reserve-mib 200` suits a card that does not drive the display. Keep 512 or more if it does.
- `--ple-io direct` reads the n-gram table from the SSD and frees about 13 GB of RAM. It needs a fast NVMe drive.
- `"undeclared_tool_calls": "call"` at the top level of the file helps clients that hide MCP tools behind a tool
  search. This branch also keeps a parameter named `function` in such calls, which Playwright's `browser_evaluate` needs.

## Build

Windows, Visual Studio with the MSVC 14.44 toolset, CUDA 13.0, Ninja, from a Visual Studio x64 prompt:

```text
cmake -S engine -B build-rtx30 -G Ninja -DCMAKE_BUILD_TYPE=Release -DQUASAR_ENABLE_CUDA=ON -DQUASAR_PORTABLE=ON -DQUASAR_GEOMETRY=q4_lite -DQUASAR_BUILD_TESTS=OFF -DCMAKE_CUDA_ARCHITECTURES=86-real
cmake --build build-rtx30 --target quasar
```

`86-real` builds for RTX 30 only. Other cards need their own architecture here and have not been tested.

## Use the built engine

1. Install Quasar and the model as usual, and stop the model.
2. Copy the folder `components\shapes\q4_lite\engine\<version>-windows-x86_64-cuda-cuda13` to a new place. It holds the
   NVIDIA and Microsoft libraries the engine needs.
3. Replace `quasar.exe` in the copy.
4. Back up `install\quasar-<model>.json`, then set `"exe"` in it to the new file and add the settings above.

To go back, restore the saved file. Quasar's updates do not change the copied folder. Tested with terminal 0.1.78 only.

## Credits

- [Niko1221](https://github.com/Niko1221/Strata) and the Quasar contributors: the engine.
- [NentoR](https://github.com/nentor): the sm_86 kernels, [pull request 8778](https://github.com/Niko1221/Strata/pull/8778).
- [Zachary Blasczyk](https://github.com/zacharyblasczyk): the dense arena and the CUDA stack setting.

Quasar is under the MIT license, and so is this branch.
