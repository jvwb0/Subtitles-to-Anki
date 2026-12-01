"""Self-hosted Qwen (llama.cpp `llama-server`) launcher, health probe, and BR-PT benchmark.

Works on both the Windows 11 desktop (RTX 4070) and the Predator Ubuntu home
server (GTX 1660 Ti 6 GB VRAM) using standard `llama-server` flags with KV-cache
prefix reuse (`--cache-reuse`).

Usage (from repo root):
    python tools/qwen_server.py status [--url http://127.0.0.1:8080]
    python tools/qwen_server.py start --model-path path/to/Qwen3-4B-Q4_K_M.gguf [--host 127.0.0.1] [--port 8080]
    python tools/qwen_server.py benchmark [--url http://127.0.0.1:8080] [--model qwen]
"""

from __future__ import annotations

import argparse
import os
import shutil
import statistics
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "App"))

from services.qwen_sense_service import QwenSenseService
from services.qwen_translation_service import QwenTranslationService

# Curated colloquial Brazilian Portuguese dialogue suite (slang, reductions,
# idioms, profanity/tone, and context-dependent homographs like manga / fui).
BR_PT_BENCHMARK_CASES = [
    (["A gente combina amanhã."], "Beleza, pode deixar comigo."),
    (["Ele ficou puto com você ontem."], "Ah, tô nem aí pra isso."),
    (["Comprei várias frutas na feira."], "Olha o tamanho dessa manga!"),
    (["Rasguei minha camisa no ônibus."], "Olha o rasgo nessa manga!"),
    (["Você já falou com ela?"], "Ainda não, tava numa reunião o dia todo."),
    (["Nossa, que vergonha ontem no jantar."], "Paguei mó mico na frente de todo mundo."),
    (["Conseguiu resolver o problema do carro?"], "Graças a Deus deu certo!"),
    (["E aí, vai sair hoje?"], "Tô a fim de ficar em casa mesmo, tô quebrado."),
    (["Você foi à praia ou ficou em casa?"], "Fui pra praia logo cedo."),
    (["Você sempre foi assim calmo?"], "Sempre fui, nunca fui de brigar."),
    (["O chefe pediu o relatório hoje."], "Vixe, eu nem comecei ainda."),
    (["A reunião acabou faz tempo."], "Pois é, ninguém me avisou."),
    (["Ele deu mole e perdeu a vaga."], "Não dá pra vacilar desse jeito."),
    (["Cê viu o que aconteceu na novela?"], "Vi nada, cheguei tarde pra caramba."),
    (["O trânsito em São Paulo hoje tá impossível."], "Nem me fale, levei duas horas pro trabalho."),
    (["Oxe, cadê o menino?"], "Saiu correndo faz uns cinco minutos."),
    (["Preciso te contar uma coisa."], "Manda ver, tô ouvindo."),
    (["Ela mandou super bem na apresentação."], "Arrasou demais, todo mundo aplaudiu."),
    (["Não sei se vai dar tempo de passar lá."], "Relaxa, qualquer coisa a gente vê depois."),
    (["Esse cara só fala besteira."], "Deixa pra lá, não vale a pena esquentar a cabeça."),
]

SENSE_BENCHMARK_CASES = [
    ("manga", "Olha o tamanho dessa manga!", ["Comprei várias frutas na feira."]),
    ("manga", "Olha o rasgo nessa manga!", ["Rasguei minha camisa no ônibus."]),
    ("fui", "Fui pra praia logo cedo.", ["Você foi à praia ou ficou em casa?"]),
    ("fui", "Sempre fui, nunca fui de brigar.", ["Você sempre foi assim calmo?"]),
    ("tava", "Ainda não, tava numa reunião o dia todo.", ["Você já falou com ela?"]),
    ("mico", "Paguei mó mico na frente de todo mundo.", ["Nossa, que vergonha ontem no jantar."]),
]


class _NoOpCache:
    def get_context_translation(self, *args, **kwargs):
        return None

    def save_context_translation(self, *args, **kwargs):
        pass

    def get_context_resolution(self, *args, **kwargs):
        return None

    def save_context_resolution(self, *args, **kwargs):
        pass


def cmd_status(args) -> int:
    svc = QwenSenseService(base_url=args.url, model=args.model, cache=_NoOpCache())
    try:
        t0 = time.perf_counter()
        ok = svc.health_check(timeout_sec=2.0)
        ms = (time.perf_counter() - t0) * 1000.0
        if ok:
            print(f"OK: llama-server reachable at {args.url} ({ms:.1f} ms)")
            return 0
        print(f"OFFLINE: no llama-server responding at {args.url}")
        return 1
    finally:
        svc.close()


_REPO_ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
_DEFAULT_LLAMA_BIN = os.path.join(_REPO_ROOT, "data", "llama", "llama-server.exe")
_DEFAULT_MODEL_PATH = os.path.join(_REPO_ROOT, "data", "models", "qwen2.5-3b-instruct-q4_k_m.gguf")


def cmd_start(args) -> int:
    binary = (
        args.llama_server
        or (_DEFAULT_LLAMA_BIN if os.path.isfile(_DEFAULT_LLAMA_BIN) else None)
        or shutil.which("llama-server")
    )
    if not binary:
        print(
            "ERROR: `llama-server` not found on PATH or in data/llama/.\n"
            "Install a CUDA build from https://github.com/ggml-org/llama.cpp/releases "
            "or pass --llama-server <path-to-llama-server.exe>."
        )
        return 2
    model_path = args.model_path or _DEFAULT_MODEL_PATH
    if not os.path.isfile(model_path):
        print(f"ERROR: model file not found: {model_path}")
        return 2

    cmd = [
        binary,
        "-m", model_path,
        "--host", args.host,
        "--port", str(args.port),
        "-ngl", str(args.gpu_layers),
        "-c", str(args.ctx),
        "-np", str(args.parallel),
        "--cache-reuse", "256",
    ]
    print("Starting llama-server:", " ".join(cmd))
    return subprocess.call(cmd)


def cmd_benchmark(args) -> int:
    tr_svc = QwenTranslationService(base_url=args.url, model=args.model, cache=_NoOpCache())
    sense_svc = QwenSenseService(base_url=args.url, model=args.model, cache=_NoOpCache())
    try:
        if not tr_svc.health_check(timeout_sec=2.0):
            print(f"OFFLINE: start llama-server at {args.url} first.")
            return 1

        print(f"=== Path 2 Contextual Translation Benchmark ({len(BR_PT_BENCHMARK_CASES)} BR-PT lines) ===")
        tr_lat: list[float] = []
        for prec, line in BR_PT_BENCHMARK_CASES:
            t0 = time.perf_counter()
            out = tr_svc._request_qwen(line, "pt", prec, [])
            ms = (time.perf_counter() - t0) * 1000.0
            tr_lat.append(ms)
            print(f"  [{ms:6.1f} ms] {line}\n             -> {out}")

        p90 = sorted(tr_lat)[int(len(tr_lat) * 0.9)]
        print(
            f"Path 2 summary: mean={statistics.mean(tr_lat):.1f} ms  "
            f"p50={statistics.median(tr_lat):.1f} ms  p90={p90:.1f} ms\n"
        )

        print(f"=== Stage 3b Contextual Sense Benchmark ({len(SENSE_BENCHMARK_CASES)} items) ===")
        s_lat: list[float] = []
        for word, sent, prec in SENSE_BENCHMARK_CASES:
            t0 = time.perf_counter()
            res = sense_svc.resolve(word, sent, "pt", "en", preceding_context=prec)
            ms = (time.perf_counter() - t0) * 1000.0
            s_lat.append(ms)
            meaning = res.get("contextual_meaning") if res else None
            ex_pt = res.get("learning_example_pt") if res else ""
            print(f"  [{ms:6.1f} ms] {word!r} in {sent!r}\n             -> {meaning} | ex: {ex_pt}")

        print(
            f"Stage 3b summary: mean={statistics.mean(s_lat):.1f} ms  "
            f"p50={statistics.median(s_lat):.1f} ms"
        )
        return 0
    finally:
        tr_svc.close()
        sense_svc.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Self-hosted Qwen (llama.cpp) helper")
    sub = parser.add_subparsers(dest="command", required=True)

    p_status = sub.add_parser("status", help="Check llama-server health")
    p_status.add_argument("--url", default="http://127.0.0.1:8080")
    p_status.add_argument("--model", default="qwen")
    p_status.set_defaults(func=cmd_status)

    p_start = sub.add_parser("start", help="Launch llama-server with optimal low-VRAM flags")
    p_start.add_argument("--model-path", default="", help="Path to quantized Qwen .gguf file (defaults to data/models/qwen2.5-3b-instruct-q4_k_m.gguf)")
    p_start.add_argument("--llama-server", default="", help="Optional path to llama-server binary")
    p_start.add_argument("--host", default="127.0.0.1", help="Use 0.0.0.0 on the Predator LAN server")
    p_start.add_argument("--port", type=int, default=8080)
    p_start.add_argument("--gpu-layers", type=int, default=99)
    p_start.add_argument("--ctx", type=int, default=2048)
    p_start.add_argument("--parallel", type=int, default=2)
    p_start.set_defaults(func=cmd_start)

    p_bench = sub.add_parser("benchmark", help="Run 20-sentence BR-PT translation & sense benchmark")
    p_bench.add_argument("--url", default="http://127.0.0.1:8080")
    p_bench.add_argument("--model", default="qwen")
    p_bench.set_defaults(func=cmd_benchmark)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
