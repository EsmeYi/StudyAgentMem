"""LLM call layer: disk cache, retries, concurrency, token counts.
Cache key = (model, messages, temperature, max_tokens, sample index), so identical calls are never repeated
and different sample indices give independent samples."""
import hashlib
import json
import os
import random
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from config import CACHE_DB, CONCURRENCY, MODELS

_con = sqlite3.connect(CACHE_DB, check_same_thread=False, timeout=120)
_con.execute("create table if not exists c (k text primary key, v text)")
_lock = threading.Lock()
_clients = {}


def _key(model_key, messages, temperature, max_tokens, idx):
    cfg = MODELS[model_key]
    parts = [cfg["model"], cfg.get("thinking_level"), messages, temperature, max_tokens, idx]
    if cfg.get("extra_body"):
        parts.append(cfg["extra_body"])
    if cfg.get("cache_tag"):
        parts.append(cfg["cache_tag"])
    s = json.dumps(parts, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(s.encode()).hexdigest()


def _client(cfg):
    name = (cfg["provider"], cfg.get("base_url"))
    if name in _clients:
        return _clients[name]
    if cfg["provider"] == "vertex":
        import google.auth
        from google import genai
        creds, _ = google.auth.default(
            scopes=["https://www.googleapis.com/auth/cloud-platform"],
            quota_project_id=cfg["project"])
        from google.genai import types as _t
        c = genai.Client(vertexai=True, project=cfg["project"],
                         location=cfg.get("location", "global"), credentials=creds,
                         http_options=_t.HttpOptions(timeout=300_000))
        _clients[name] = c
        return c
    import openai
    c = openai.OpenAI(base_url=cfg["base_url"], api_key=os.environ[cfg["key_env"]], max_retries=0, timeout=3600)
    _clients[name] = c
    return c


# GPT-5.6: the responses used in the paper are archived in runs_*; the calling code is not included.
def _gpt(cfg, msgs):
    raise NotImplementedError("GPT-5.6 responses are archived in runs_*; the calling code is not included in this package.")


def _call(model_key, messages, temperature, max_tokens, idx):
    cfg = MODELS[model_key]
    p = cfg["provider"]
    msgs = [dict(m) for m in messages]
    if p == "gpt":
        return _gpt(cfg, msgs)
    c = _client(cfg)
    if p == "vertex":
        from google.genai import types
        system = "\n".join(m["content"] for m in msgs if m["role"] == "system")
        contents = [types.Content(role="model" if m["role"] == "assistant" else "user",
                                  parts=[types.Part(text=m["content"])])
                    for m in msgs if m["role"] != "system"]
        gc = dict(temperature=temperature,
                  max_output_tokens=max_tokens + cfg.get("think_extra", 0))
        if system:
            gc["system_instruction"] = system
        if cfg.get("thinking_level"):
            gc["thinking_config"] = types.ThinkingConfig(thinking_level=cfg["thinking_level"])
        r = c.models.generate_content(model=cfg["model"], contents=contents,
                                      config=types.GenerateContentConfig(**gc))
        u = r.usage_metadata
        think = (u.thoughts_token_count or 0) if u else 0
        return dict(text=r.text or "", in_tok=(u.prompt_token_count or 0) if u else 0,
                    out_tok=((u.candidates_token_count or 0) if u else 0) + think,
                    think_tok=think)
    r = c.chat.completions.create(model=cfg["model"], messages=msgs, temperature=temperature,
                                  max_tokens=max_tokens, extra_body=cfg.get("extra_body"))
    u = r.usage
    return dict(text=r.choices[0].message.content or "",
                in_tok=getattr(u, "prompt_tokens", 0), out_tok=getattr(u, "completion_tokens", 0))


def chat(model_key, messages, temperature=0.7, max_tokens=2048, idx=0):
    k = _key(model_key, messages, temperature, max_tokens, idx)
    with _lock:
        row = _con.execute("select v from c where k=?", (k,)).fetchone()
    if row:
        return json.loads(row[0])
    last = None
    for attempt in range(12):
        try:
            out = _call(model_key, messages, temperature, max_tokens, idx)
            with _lock:
                _con.execute("insert or replace into c values (?,?)", (k, json.dumps(out)))
                _con.commit()
            return out
        except Exception as e:
            last = e
            wait = 2 ** min(attempt, 6) * (2 if "429" in str(e) else 1)
            time.sleep(min(180, wait) + random.random() * 3)
    raise RuntimeError(f"LLM call failed after retries: {last!r}")


def chat_many(jobs, workers=None):
    """jobs: list of dict(model_key, messages, temperature, max_tokens, idx). Returns results in order."""
    workers = workers or CONCURRENCY
    done = [0]

    def run(j):
        r = chat(**j)
        done[0] += 1
        if done[0] % 100 == 0:
            print(f"  {done[0]}/{len(jobs)}", flush=True)
        return r

    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(run, jobs))
