"""Model configuration: Gemini on Vertex AI (set VERTEX_PROJECT) and GPT-5.6 (see llm.py).
Local Qwen3 / Llama models served with vLLM are added through LOCAL_BASE_URL and LOCAL_MODELS (see below)."""
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
MEM = os.path.join(ROOT, "mem")
CACHE_DB = os.path.join(ROOT, "cache.sqlite")
CONCURRENCY = int(os.environ.get("CONCURRENCY", "16"))

VERTEX = dict(provider="vertex", project=os.environ.get("VERTEX_PROJECT"), location="global")

MODELS = {
    "actor_s": dict(VERTEX, model="gemini-3.1-flash-lite", thinking_level="MINIMAL"),
    "actor_m": dict(VERTEX, model="gemini-3.5-flash", thinking_level="MINIMAL"),
    "actor_s_low": dict(VERTEX, model="gemini-3.1-flash-lite", thinking_level="LOW", think_extra=4096),
    "actor_s_med": dict(VERTEX, model="gemini-3.1-flash-lite", thinking_level="MEDIUM", think_extra=8192),
    "actor_s_hi": dict(VERTEX, model="gemini-3.1-flash-lite", thinking_level="HIGH", think_extra=8192),
    "actor_l": dict(VERTEX, model="gemini-3.1-pro-preview", thinking_level="LOW", think_extra=2048),
    # GPT-5.6 (responses archived; calling code not included); thinking_level is the reasoning effort
    **{f"gpt_{t}{'_hi' if e == 'high' else ''}": dict(provider="gpt", model=f"gpt-5.6-{t}", thinking_level=e)
       for t in ("luna", "terra", "sol") for e in ("low", "high")},
}

_LB = os.environ.get("LOCAL_BASE_URL")
if _LB:
    os.environ.setdefault("LOCAL_API_KEY", "EMPTY")
    for _item in filter(None, os.environ.get("LOCAL_MODELS", "").split(",")):
        _name, _model = _item.split("=", 1)
        MODELS[_name.strip()] = dict(
            provider="openai", base_url=_LB, key_env="LOCAL_API_KEY", model=_model.strip(), cache_tag=_name.strip().replace("_think", ""),
            extra_body={"chat_template_kwargs": {"enable_thinking": _name.strip().endswith("_think")},
                        **({"repetition_penalty": float(os.environ["LOCAL_REP_PENALTY"])} if os.environ.get("LOCAL_REP_PENALTY") else {})})

