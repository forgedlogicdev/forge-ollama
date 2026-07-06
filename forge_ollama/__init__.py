#!/usr/bin/env python3
"""Forge Ollama — friendly model manager CLI for Ollama.

Usage:
  forge-ollama list           List all installed models
  forge-ollama show <name>    Show model details (params, ctx, quant)
  forge-ollama status         Check which models are loaded in memory
  forge-ollama pull <name>    Download a model
  forge-ollama remove <name>  Delete a model
  forge-ollama bench [name]   Run a quick benchmark
  forge-ollama running        Show which models are in VRAM/RAM

All commands hit the Ollama REST API at $OLLAMA_HOST or http://localhost:11434.
"""

import json
import os
import sys
import time
import urllib.request
import urllib.error

OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def api_get(path, timeout=10):
    url = f"{OLLAMA_HOST}{path}"
    req = urllib.request.Request(url)
    resp = urllib.request.urlopen(req, timeout=timeout)
    return json.loads(resp.read().decode())

def api_post(path, data, timeout=120):
    url = f"{OLLAMA_HOST}{path}"
    payload = json.dumps(data).encode()
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    resp = urllib.request.urlopen(req, timeout=timeout)
    return json.loads(resp.read().decode())

def fmt_size(gb):
    if gb < 1:
        return f"{int(gb * 1000)} MB"
    return f"{gb:.1f} GB"

def fmt_time(ts):
    import datetime
    return datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")

def bar(pct, width=20):
    filled = int(width * pct / 100)
    return "[" + "=" * filled + " " * (width - filled) + "]"

# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------
def cmd_list():
    try:
        models = api_get("/api/tags").get("models", [])
    except Exception as e:
        print(f"  Could not reach Ollama at {OLLAMA_HOST}")
        print(f"  Error: {e}")
        return 1

    if not models:
        print("  No models installed.")
        return 0

    print(f"  {'MODEL':<30} {'SIZE':>8}   {'MODIFIED':<16}  {'ID'}")
    print(f"  {'-'*30} {'-'*8}   {'-'*16}  {'-'*12}")
    for m in sorted(models, key=lambda m: m.get("modified_at", ""), reverse=True):
        name = m["name"]
        size = fmt_size(m.get("size", 0) / (1024**3))
        mod = fmt_time(m.get("modified_at", "").timestamp()) if isinstance(m.get("modified_at"), str) and "T" in m.get("modified_at", "") else m.get("modified_at", "?")[:16]
        digest = m.get("digest", "")[:12]
        print(f"  {name:<30} {size:>8}   {mod:<16}  {digest}")

    total_gb = sum(m.get("size", 0) for m in models) / (1024**3)
    print(f"\n  {len(models)} models, {fmt_size(total_gb)} total")

def cmd_show(name=None):
    if not name:
        print("  Usage: forge-ollama show <model-name>")
        return 1

    try:
        info = api_post("/api/show", {"name": name})
    except Exception as e:
        print(f"  Model '{name}' not found or Ollama unreachable.")
        return 1

    details = info.get("details", {})
    model_info = info.get("model_info", {})

    print(f"  Model:       {name}")
    print(f"  Family:      {details.get('family', 'unknown')}")
    print(f"  Parameters:  {details.get('parameter_size', 'unknown')}")
    print(f"  Quantization:{details.get('quantization_level', 'unknown')}")
    print(f"  Format:      {details.get('format', 'unknown')}")

    # Context size
    ctx_keys = [k for k in model_info if "context" in k.lower() or "ctx" in k.lower() or "rope" in k.lower()]
    for k in ctx_keys[:4]:
        print(f"  {k}:{' ' * (13 - len(k))}{model_info[k]}")

    # Template
    template = info.get("template", "")
    if template:
        clean = template.replace("\n", " ")[:100]
        print(f"  Template:    {clean}...")

    # Stops
    params = info.get("parameters", "")
    print(f"  Parameters:  {params[:120]}")

def cmd_status():
    try:
        running = api_get("/api/ps").get("models", [])
    except Exception:
        print(f"  Ollama not running at {OLLAMA_HOST}")
        return 1

    if not running:
        print("  No models loaded in memory.")
        return 0

    print(f"  {'MODEL':<25} {'SIZE':>8}   {'GPU':>6}   {'UNTIL'}")
    print(f"  {'-'*25} {'-'*8}   {'-'*6}   {'-'*6}")
    for m in running:
        name = m.get("name", "?")
        size = fmt_size(m.get("size", 0) / (1024**3))
        gpu = "yes" if m.get("details", {}).get("gpu") else "no"
        until = m.get("expires_at", "?")[:16]
        print(f"  {name:<25} {size:>8}   {gpu:>6}   {until}")

    total_gb = sum(m.get("size", 0) for m in running) / (1024**3)
    vram_used = total_gb if any(m.get("details", {}).get("gpu") for m in running) else 0
    print(f"\n  {len(running)} model(s) loaded. VRAM: {fmt_size(vram_used)}. RAM: {fmt_size(total_gb - vram_used)}")

def cmd_pull(name=None):
    if not name:
        print("  Usage: forge-ollama pull <model-name>")
        return 1

    print(f"  Pulling {name}...")
    try:
        data = json.dumps({"name": name}).encode()
        req = urllib.request.Request(
            f"{OLLAMA_HOST}/api/pull",
            data=data,
            headers={"Content-Type": "application/json"}
        )
        resp = urllib.request.urlopen(req, timeout=300)
        last = None
        for line in resp:
            try:
                status = json.loads(line.decode().strip())
                last = status
                if "completed" in status and "total" in status:
                    done = status["completed"]
                    total = status["total"]
                    pct = int(done / total * 100) if total else 0
                    print(f"\r  {bar(pct)} {pct}%", end="", flush=True)
            except Exception:
                pass
        print()
        print(f"  Done: {name}")
    except Exception as e:
        print(f"  Error: {e}")
        return 1

def cmd_remove(name=None):
    if not name:
        print("  Usage: forge-ollama remove <model-name>")
        return 1
    try:
        api_post("/api/delete", {"name": name})
        print(f"  Removed: {name}")
    except Exception as e:
        print(f"  Error: {e}")
        return 1

def cmd_bench(name=None):
    if not name:
        models = api_get("/api/tags").get("models", [])
        if not models:
            print("  No models installed.")
            return 1
        name = models[0]["name"]

    prompt = "Hello, how are you?"
    print(f"  Benchmarking: {name}")
    print(f"  Prompt: \"{prompt}\"")
    print(f"  Generating 50 tokens...")

    data = {
        "model": name,
        "prompt": prompt,
        "stream": False,
        "options": {"num_predict": 50, "temperature": 0}
    }

    try:
        t0 = time.time()
        result = api_post("/api/generate", data, timeout=60)
        t1 = time.time()

        eval_count = result.get("eval_count", 0)
        prompt_eval_count = result.get("prompt_eval_count", 0)
        total_duration = result.get("total_duration", 0) / 1e9
        load_duration = result.get("load_duration", 0) / 1e9
        prompt_eval_duration = result.get("prompt_eval_duration", 0) / 1e9
        eval_duration = result.get("eval_duration", 0) / 1e9

        print()
        print(f"  Total:         {total_duration:.2f}s")
        print(f"  Load:          {load_duration:.1f}ms")
        print(f"  Prompt eval:   {prompt_eval_count} tokens @ {prompt_eval_count / prompt_eval_duration:.1f} tok/s ({prompt_eval_duration:.2f}s)")
        print(f"  Generation:    {eval_count} tokens @ {eval_count / eval_duration:.1f} tok/s ({eval_duration:.2f}s)")
        print(f"  Wall time:     {t1 - t0:.2f}s")

    except Exception as e:
        print(f"  Error: {e}")
        return 1

COMMANDS = {
    "list": (cmd_list, "List all installed models"),
    "ls": (cmd_list, "Alias for list"),
    "show": (cmd_show, "Show model details"),
    "info": (cmd_show, "Alias for show"),
    "status": (cmd_status, "Which models are loaded in memory?"),
    "ps": (cmd_status, "Alias for status"),
    "running": (cmd_status, "Alias for status"),
    "pull": (cmd_pull, "Download a model"),
    "install": (cmd_pull, "Alias for pull"),
    "remove": (cmd_remove, "Delete a model"),
    "rm": (cmd_remove, "Alias for remove"),
    "bench": (cmd_bench, "Run a quick benchmark"),
    "benchmark": (cmd_bench, "Alias for bench"),
}

def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help", "help"):
        print("Forge Ollama — friendly model manager CLI")
        print(f"\n  Host: {OLLAMA_HOST}")
        print("\n  Commands:")
        seen = set()
        for name, (fn, desc) in COMMANDS.items():
            if fn not in seen:
                seen.add(fn)
                aliases = [k for k, (f, _) in COMMANDS.items() if f is fn]
                print(f"  {', '.join(aliases):20} {desc}")
        return

    cmd = sys.argv[1].lower()
    args = sys.argv[2:]

    if cmd in COMMANDS:
        fn = COMMANDS[cmd][0]
        if cmd in ("show", "info", "pull", "install", "remove", "rm"):
            fn(args[0] if args else None)
        elif cmd in ("bench", "benchmark"):
            fn(args[0] if args else None)
        else:
            fn()
    else:
        print(f"  Unknown: {cmd}")
        print(f"  Try: forge-ollama --help")

if __name__ == "__main__":
    main()
