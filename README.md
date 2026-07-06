# Forge Ollama

**Friendly CLI model manager for Ollama.** List, inspect, benchmark, pull, remove — all from the terminal. Zero dependencies beyond Python stdlib.

## Quick start

```bash
pip install forge-ollama
forge-ollama list
```

## Commands

```bash
forge-ollama list        # All installed models (size, date, digest)
forge-ollama status      # Which models are loaded in memory right now
forge-ollama show mistral # Model details (params, context, quant, template)
forge-ollama pull llama3.2 # Download a model with progress bar
forge-ollama bench        # Quick benchmark (50 tokens, single prompt)
forge-ollama remove old-model # Delete a model
```

## Example

```
$ forge-ollama list
  MODEL                          SIZE   MODIFIED          ID
  glyph:latest                   4.4 GB 2026-07-06 03:39 fee515296169
  mistral:7b-instruct-q4_K_M    4.4 GB 2026-07-06 03:23 1a85656b534f
  gemma2:9b-instruct-q4_K_M     5.8 GB 2026-07-05 19:00 c20bec88025f

  3 models, 14.6 GB total

$ forge-ollama status
  MODEL                    SIZE   GPU    UNTIL
  glyph:latest             4.4 GB no     forever

  1 model(s) loaded. VRAM: 0.0 B. RAM: 4.4 GB

$ forge-ollama show glyph
  Model:       glyph
  Family:      llama
  Parameters:  7B
  Quantization: Q4_K_M
  ...

$ forge-ollama bench glyph
  Generation: 50 tokens @ 7.3 tok/s
```

## Config

Set `OLLAMA_HOST` if your Ollama isn't at `localhost:11434`:

```bash
export OLLAMA_HOST=http://192.168.1.50:11434
forge-ollama list
```

## License

MIT © Forged Logic

## Support

Tips keep the forge lit. Send SOL:

```
GyhqwvFv4ZX3co7T2tziLZTU1vMJoYjfJx2dpG3FPXsc
```
