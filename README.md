# Quasar

An engine and server that run **Qwen4-35B-A3B** on a laptop with an 8 GB RTX 30 card and 64 GB of RAM: about 90 tokens
per second for one request, and about 87 for three at once. Agents connect through an OpenAI- and Anthropic-compatible
API.

Quasar is a fork of [Strata](https://github.com/Niko1221/Strata), developed on its own. A release of Quasar
has the number of the Strata version it contains. It keeps the other models and platforms of Strata, but only the
configuration above is tuned and tested here.

[Settings](docs/RTX3070_LAPTOP.md#settings) · [Build](docs/RTX3070_LAPTOP.md#build) ·
[Documentation](docs/README.md) · [Issues](https://github.com/MMadmer/Quasar/issues)

## Results

Core i7-11800H, RTX 3070 Laptop 8 GB, 64 GB DDR4-3200, Windows 11, Qwen4-35B-A3B Q4_K_M, 256K context. Tokens per second.

| Test | Strata 0.1.78, as its setup configures it | Quasar 0.2.33 |
| --- | ---: | ---: |
| Code, one request | 61.7 | **88-100** |
| Three requests at once, together | not measured | **87** |
| After a prompt of 88K tokens | not measured | **82-89** |
| Reading that prompt | not measured | **2,040** |

The Strata column was measured with a 128K context. The conditions and the older results are in
[docs/RTX3070_LAPTOP.md](docs/RTX3070_LAPTOP.md#results).

## What is different from Strata

- **Parallel requests.** The CPU computes the experts of one group of requests while the GPU runs the other. Three
  requests at once went from 71 to 87 tokens per second.
- **Drafts for parallel requests.** Every request gets its own chain of MTP drafts, and captured graphs are reused
  instead of filling the VRAM.
- **Settings for 8 GB of VRAM and 64 GB of RAM**, for one request and for three.
- **Full AVX-512 speed on more CPUs.** The fast expert rows for one and two tokens no longer require Zen 5.
- **No Windows power throttling** of the engine, also when Task Scheduler starts it.
- **More reliable tool calls.** Calls of tools without a schema keep a parameter named `function`, which Playwright's
  `browser_evaluate` needs.
- **A way out of looping reasoning.** With `"reasoning_loop_recovery": "close"` the server closes a reasoning that
  repeats itself, and the model goes on to its answer.
- **RTX 30 kernels and more free VRAM**, collected from two contributors' branches. See [Credits](#credits).

Most engine changes are off until their settings are added.

## Requirements

- Windows x64 and an NVIDIA RTX 30 card, driver 580 or newer.
- 64 GB of RAM.
- A GGUF of Qwen4-35B-A3B, for example
  [Swift-Qwen4-35B-A3B-Heretic](https://huggingface.co/Madmer/Swift-Qwen4-35B-A3B-Heretic-GGUF).

## Install

Download `Quasar-<version>-windows-x64-rtx30.zip` from [Releases](https://github.com/MMadmer/Quasar/releases), unpack it and
run in its folder:

```text
quasar launch --model-path <model folder> --context 256k
```

The first start prepares the model. The server then answers on `http://127.0.0.1:8080`. `quasar launch --stop` stops it, and
`quasar launch` without arguments opens a menu.

The release runs with standard settings. The speeds above were measured with
[settings for that laptop](docs/RTX3070_LAPTOP.md#settings).

For another card, [build the engine](docs/RTX3070_LAPTOP.md#build) yourself.

## Branches

- `quasar`: this engine.
- `upstream`: the taken Strata versions under the new name. See [docs/UPSTREAM.md](docs/UPSTREAM.md).
- `rtx3070-laptop`: the fork before it was renamed.

## Credits

- [Niko1221](https://github.com/Niko1221/Strata) and the Strata contributors: the engine Quasar is based on.
- [NentoR](https://github.com/nentor): the RTX 30 kernels, [pull request 8778](https://github.com/Niko1221/Strata/pull/8778).
- [Zachary Blasczyk](https://github.com/zacharyblasczyk): the dense weight arena and the CUDA stack setting.
- [Madmer](https://github.com/MMadmer): Quasar, its changes, settings and measurements.

Quasar is not affiliated with the Strata project. Please report its problems
[here](https://github.com/MMadmer/Quasar/issues).

## License

[MIT](LICENSE), as Strata.
