# Quasar for RTX 30 laptops

A fork of the [Quasar](https://github.com/Niko1221/Strata) engine, tuned to run **Qwen4-35B-A3B Q4_K_M** on a laptop with
an 8 GB RTX 30 card and 64 GB of RAM. On the RTX 3070 Laptop it was made for, a code prompt went from 62 to 92 tokens per
second.

**[Download](https://github.com/MMadmer/Strata/releases/latest)** · [Settings](docs/RTX3070_LAPTOP.md#settings) ·
[Build](docs/RTX3070_LAPTOP.md#build) · [Issues](https://github.com/MMadmer/Strata/issues)

## Results

Core i7-11800H, RTX 3070 Laptop 8 GB, 64 GB DDR4-3200, Windows 11. Tokens per second, one run per cell. "Before" is
Quasar 0.1.78 as its setup configured it.

| Prompt | Before | This fork |
| --- | ---: | ---: |
| Code | 61.7 | **91.7** |
| Russian prose | 60.0 | **76.9** |
| Agent, about 12K tokens | 49.3 | **65.6** |
| After a prompt of 57,774 tokens | 45.0 | **62.6** |
| Reading that prompt | 1,017 | **1,382** |

The conditions, and later results with a 256K context, are in [docs/RTX3070_LAPTOP.md](docs/RTX3070_LAPTOP.md#results).

## What is different

- **Settings for 8 GB of VRAM and 64 GB of RAM.** The largest gain came from a lower PCIe share.
- **Full AVX-512 speed on more CPUs.** The fast expert rows for one and two tokens no longer require Zen 5.
- **No Windows power throttling** of the engine, also when Task Scheduler starts it.
- **More reliable tool calls.** Calls of tools without a schema keep a parameter named `function`, which Playwright's
  `browser_evaluate` needs.
- **RTX 30 kernels and more free VRAM**, collected from two contributors' branches. See [Credits](#credits).

The engine changes are off until their settings are added.

## Requirements

- Windows x64 and an RTX 30 card. Other cards are not supported by the ready-made file.
- 64 GB of RAM for the settings as written.
- An installed [Quasar](https://github.com/Niko1221/Strata/releases) with the model. Tested with terminal 0.1.78.

## Install

1. Download the archive from the [latest release](https://github.com/MMadmer/Strata/releases/latest).
2. Stop the model and copy Quasar's engine folder to a new place.
3. Replace `quasar.exe` in the copy with the one from the archive.
4. Point the model's settings file to it and add the settings.

The exact paths, the settings and the way back are in
[docs/RTX3070_LAPTOP.md](docs/RTX3070_LAPTOP.md#use-the-built-engine).

## Branches

- `rtx3070-laptop`: this fork.
- `main`: a copy of the original project. Its documentation in [docs](docs/README.md) applies here as well.

## Credits

- [Niko1221](https://github.com/Niko1221/Strata) and the Quasar contributors: the engine this fork is based on.
- [NentoR](https://github.com/nentor): the RTX 30 kernels, [pull request 8778](https://github.com/Niko1221/Strata/pull/8778).
- [Zachary Blasczyk](https://github.com/zacharyblasczyk): the dense weight arena and the CUDA stack setting.
- [Madmer](https://github.com/MMadmer): this fork, its settings, changes and measurements.

This fork is not affiliated with the Quasar project. Please report its problems [here](https://github.com/MMadmer/Strata/issues).

## License

[MIT](LICENSE), as the original.
