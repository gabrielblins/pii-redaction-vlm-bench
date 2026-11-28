"""Minimal OpenAI-compatible chat client (OpenRouter, Ollama, vLLM, llama.cpp...).

One code path for cloud and local models: only `base_url` / key differ, both
set per provider in configs/models.toml. Responses are cached on disk so a
re-run never pays twice for the same (model, prompt, image).
"""
from __future__ import annotations

import base64
import hashlib
import json
import mimetypes
import os
import re
import time
import tomllib
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent


def load_env(path: Path = ROOT / ".env") -> None:
    """Tiny .env reader (KEY=VALUE per line); existing env vars win."""
    if path.exists():
        for line in path.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip("'\""))


def image_part(path: str | Path) -> dict:
    mime = mimetypes.guess_type(str(path))[0] or "image/png"
    b64 = base64.b64encode(Path(path).read_bytes()).decode()
    return {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}}


def parse_json(text: str) -> dict | list | None:
    """Best-effort extraction of the first JSON object/array in a model reply."""
    if not text:
        return None
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, flags=re.S)
    candidates = [fenced.group(1)] if fenced else []
    candidates.append(text)
    for cand in candidates:
        cand = cand.strip()
        for opener, closer in (("{", "}"), ("[", "]")):
            i, j = cand.find(opener), cand.rfind(closer)
            if i != -1 and j > i:
                try:
                    return json.loads(cand[i:j + 1])
                except json.JSONDecodeError:
                    continue
    return None


class Client:
    def __init__(self, config: str | Path = ROOT / "configs" / "models.toml",
                 cache_dir: str | Path = ROOT / "outputs" / "cache"):
        load_env()
        self.cfg = tomllib.loads(Path(config).read_text())
        self.cache = Path(cache_dir)
        self.cache.mkdir(parents=True, exist_ok=True)

    def model(self, key: str) -> dict:
        if key not in self.cfg["models"]:
            raise KeyError(f"model '{key}' not in config; available: {sorted(self.cfg['models'])}")
        return self.cfg["models"][key]

    def chat(self, key: str, messages: list[dict], max_tokens: int = 8000,
             temperature: float = 0.0, use_cache: bool = True, extra: dict | None = None) -> dict:
        m = self.model(key)
        prov = self.cfg["providers"][m["provider"]]
        extra = dict(extra or {})
        if prov.get("image_detail"):  # OpenAI: "auto" may pick the low-detail path for small scans
            messages = [{**msg, "content": [
                {**part, "image_url": {**part["image_url"], "detail": prov["image_detail"]}}
                if isinstance(part, dict) and part.get("type") == "image_url" else part
                for part in msg["content"]]} if isinstance(msg.get("content"), list) else msg
                for msg in messages]
        payload = {"model": m["id"], "messages": messages,
                   prov.get("max_tokens_param", "max_tokens"): max_tokens}
        if not prov.get("omit_temperature"):  # OpenAI reasoning models reject a non-default temperature
            payload["temperature"] = temperature
        if m["provider"] == "openrouter":
            payload["usage"] = {"include": True}  # returns billed cost per call
        else:
            extra.pop("plugins", None)  # OpenRouter-only field
        payload.update({**m.get("extra", {}), **extra})
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        cpath = self.cache / f"{digest}.json"
        if use_cache and cpath.exists():
            return {**json.loads(cpath.read_text()), "cached": True}

        headers = {"Content-Type": "application/json"}
        api_key = os.environ.get(prov.get("api_key_env") or "", "")
        if prov.get("api_key_env") and not api_key:
            raise RuntimeError(f"set {prov['api_key_env']} (env var or .env file) to call '{key}'")
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        last = ""
        for attempt in range(5):
            t0 = time.time()
            try:
                r = requests.post(prov["base_url"].rstrip("/") + "/chat/completions",
                                  headers=headers, json=payload, timeout=prov.get("timeout", 300))
            except requests.RequestException as e:
                last = f"network: {e}"
                time.sleep(2 ** attempt)
                continue
            if r.status_code in (408, 429) or r.status_code >= 500:
                last = f"http {r.status_code}: {r.text[:200]}"
                time.sleep(2 ** attempt * 2)
                continue
            if r.status_code != 200:
                raise RuntimeError(f"{key}: http {r.status_code}: {r.text[:500]}")
            body = r.json()
            if "error" in body or not body.get("choices"):
                last = f"api error: {json.dumps(body)[:300]}"
                time.sleep(2 ** attempt * 2)
                continue
            msg = body["choices"][0]["message"]
            usage = body.get("usage") or {}
            if "cost" not in usage and "price" in m:  # providers that do not bill-report: list price
                usage["cost"] = (usage.get("prompt_tokens", 0) * m["price"][0]
                                 + usage.get("completion_tokens", 0) * m["price"][1]) / 1e6
            out = {"text": msg.get("content") or "", "usage": usage,
                   "finish_reason": body["choices"][0].get("finish_reason"),
                   "latency": round(time.time() - t0, 3)}
            if out["text"]:  # never cache empty replies
                cpath.write_text(json.dumps(out))
            return {**out, "cached": False}
        raise RuntimeError(f"{key}: giving up after retries ({last})")
