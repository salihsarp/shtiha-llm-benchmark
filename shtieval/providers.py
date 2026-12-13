"""Local model clients (standard library only).

Ollama native API (/api/chat) is the default: unlike Ollama's OpenAI-compatible endpoint it accepts num_ctx, seed and
`think`, and it reports prompt/eval token counts and timings. An OpenAI-compatible client (vLLM, LM Studio) is kept
for the GPU workstation.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

# Sampling settings per model family (matched by substring of the model tag). Taken from the vendors' model cards as
# used in the MedAgent study (Oct 2026); re-check the cards before the main run and record any change in the plan.
MODEL_SETTINGS = [
    ("gpt-oss", {"think": "medium", "options": {"temperature": 1.0, "top_p": 1.0}}),
    ("qwen3", {"think": True, "options": {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "presence_penalty": 1.5}}),
    ("gemma4", {"think": True, "options": {"temperature": 1.0, "top_p": 0.95, "top_k": 64}}),
    ("turkish-gemma", {"think": None, "options": {}, "num_ctx": 8192, "closed_book_only": True}),
    ("mistral", {"think": None, "options": {"temperature": 0.15}}),
]
DEFAULT_NUM_CTX = 40960
DEFAULT_NUM_PREDICT = 12288


def settings_for(model: str) -> dict:
    m = model.lower()
    for key, s in MODEL_SETTINGS:
        if key in m:
            return {"family": key, **json.loads(json.dumps(s))}
    return {"family": "default", "think": None, "options": {}}


def _post(url, payload, timeout):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"content-type": "application/json"},
                                 method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def _get(url, timeout=10):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode())


class Ollama:
    def __init__(self, model: str, base_url: str = "http://localhost:11434", num_ctx: int | None = None,
                 num_predict: int = DEFAULT_NUM_PREDICT, think=None, options: dict | None = None,
                 keep_alive: str = "30m"):
        s = settings_for(model)
        self.model, self.base = model, base_url.rstrip("/")
        self.num_ctx = num_ctx or s.get("num_ctx", DEFAULT_NUM_CTX)
        self.num_predict = num_predict
        self.think = s.get("think") if think is None else think
        self.options = dict(s.get("options", {}))
        self.options.update(options or {})
        self.keep_alive = keep_alive
        self.closed_book_only = s.get("closed_book_only", False)

    def describe(self) -> dict:
        return {"num_ctx": self.num_ctx, "num_predict": self.num_predict, "think": self.think,
                "options": self.options}

    def version(self) -> str:
        try:
            return _get(f"{self.base}/api/version").get("version", "?")
        except Exception as e:  # noqa: BLE001
            return f"unreachable ({e!r})"

    def model_info(self) -> dict:
        """Digest, size and quantisation of the local model (for the Methods section)."""
        try:
            tags = _get(f"{self.base}/api/tags").get("models", [])
        except Exception:  # noqa: BLE001
            return {}
        for t in tags:
            if t.get("name") == self.model or t.get("model") == self.model:
                d = t.get("details", {})
                return {"digest": t.get("digest"), "size_bytes": t.get("size"), "family": d.get("family"),
                        "parameter_size": d.get("parameter_size"), "quantization": d.get("quantization_level")}
        return {}

    def complete(self, system: str, user: str, seed: int = 1000, retries: int = 4) -> dict:
        opts = dict(self.options, num_ctx=self.num_ctx, num_predict=self.num_predict, seed=seed)
        req = {"model": self.model, "stream": False, "keep_alive": self.keep_alive, "options": opts,
               "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        if self.think is not None:
            req["think"] = self.think
        last = None
        for attempt in range(retries):
            t0 = time.time()
            try:
                r = _post(f"{self.base}/api/chat", req, timeout=3600)
                msg = r.get("message", {})
                return {"text": msg.get("content") or "", "thinking": msg.get("thinking") or "",
                        "usage": {"input_tokens": r.get("prompt_eval_count", 0),
                                  "output_tokens": r.get("eval_count", 0)},
                        "stop_reason": r.get("done_reason"),
                        "timing_s": {k: round((r.get(k) or 0) / 1e9, 2) for k in
                                     ("total_duration", "load_duration", "prompt_eval_duration", "eval_duration")},
                        "latency_s": round(time.time() - t0, 2), "error": None,
                        "think_used": req.get("think")}
            except urllib.error.HTTPError as e:
                body = e.read().decode(errors="replace")[:500]
                last = f"HTTP {e.code}: {body}"
                if e.code == 400 and "think" in body.lower() and "think" in req:
                    req.pop("think")            # model does not support thinking
                    continue
                if e.code == 404:
                    break                       # model not pulled
                time.sleep(min(60, 5 * 2 ** attempt))
            except Exception as e:  # noqa: BLE001 - server busy / restarting / timeout
                last = repr(e)
                time.sleep(min(60, 5 * 2 ** attempt))
        return {"text": "", "thinking": "", "usage": {}, "stop_reason": None, "timing_s": {}, "latency_s": None,
                "error": last, "think_used": req.get("think")}


class OpenAICompat:
    """OpenAI-compatible /v1/chat/completions (vLLM on the GPU workstation). Context length is set on the server."""

    def __init__(self, model: str, base_url: str, num_predict: int = DEFAULT_NUM_PREDICT, options: dict | None = None):
        s = settings_for(model)
        self.model, self.base, self.num_predict = model, base_url.rstrip("/"), num_predict
        self.options = dict(s.get("options", {}))
        self.options.update(options or {})
        self.closed_book_only = s.get("closed_book_only", False)
        self.num_ctx, self.think = None, None

    def describe(self) -> dict:
        return {"num_predict": self.num_predict, "options": self.options, "server": "openai-compatible"}

    def version(self) -> str:
        return "openai-compatible"

    def model_info(self) -> dict:
        return {}

    def complete(self, system: str, user: str, seed: int = 1000, retries: int = 4) -> dict:
        req = {"model": self.model, "max_tokens": self.num_predict, "seed": seed,
               "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        for k in ("temperature", "top_p", "top_k", "presence_penalty"):
            if k in self.options:
                req[k] = self.options[k]
        last = None
        for attempt in range(retries):
            t0 = time.time()
            try:
                r = _post(f"{self.base}/chat/completions", req, timeout=3600)
                m = r["choices"][0]["message"]
                u = r.get("usage", {})
                return {"text": m.get("content") or "", "thinking": m.get("reasoning_content") or "",
                        "usage": {"input_tokens": u.get("prompt_tokens", 0),
                                  "output_tokens": u.get("completion_tokens", 0)},
                        "stop_reason": r["choices"][0].get("finish_reason"), "timing_s": {},
                        "latency_s": round(time.time() - t0, 2), "error": None, "think_used": None}
            except Exception as e:  # noqa: BLE001
                last = repr(e)
                time.sleep(min(60, 5 * 2 ** attempt))
        return {"text": "", "thinking": "", "usage": {}, "stop_reason": None, "timing_s": {}, "latency_s": None,
                "error": last, "think_used": None}
