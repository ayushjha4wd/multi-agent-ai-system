"""
Shared LLM factory used by every agent -- backed by open-source models via
Hugging Face, not a paid API key.

Two backends are supported, chosen with the HF_BACKEND env var:

  * "inference_api" (default) -- calls an open-source instruct model
    (e.g. Qwen2.5-7B-Instruct) through Hugging Face's hosted Inference
    API. Needs a free HUGGINGFACEHUB_API_TOKEN (https://huggingface.co/settings/tokens)
    but no GPU/local compute and no OpenAI account.
  * "local" -- downloads and runs a small open-source instruct model
    fully offline via `transformers`, so no token and no network call at
    inference time. Needs `torch` + `transformers` installed
    (see requirements-local.txt) and enough RAM/CPU (or a GPU) to run
    the chosen model.

Centralising this in one function means:
  * swapping the model/provider/backend is a config change, not a code
    change -- every agent talks to `call_llm()` only,
  * tests can monkeypatch `call_llm` per-agent-module to inject a fake,
    deterministic response so the whole graph can be exercised without
    hitting a real model at all (see tests/test_workflow.py).
"""

from __future__ import annotations

import os
from functools import lru_cache


class LLMNotConfiguredError(RuntimeError):
    pass


DEFAULT_INFERENCE_API_MODEL = "Qwen/Qwen2.5-7B-Instruct"
DEFAULT_LOCAL_MODEL = "Qwen/Qwen2.5-1.5B-Instruct"


@lru_cache(maxsize=1)
def get_llm(temperature: float = 0.2):
    """Return a LangChain chat model backed by an open-source HF model.

    Swap this out for ChatAnthropic, ChatOllama, etc. if you'd rather use
    a different provider -- every agent talks to this function only, not
    to a specific SDK.
    """
    backend = os.environ.get("HF_BACKEND", "inference_api").lower()

    if backend == "local":
        return _build_local_chat_model(temperature)
    return _build_inference_api_chat_model(temperature)


def _build_inference_api_chat_model(temperature: float):
    token = os.environ.get("HUGGINGFACEHUB_API_TOKEN")
    if not token:
        raise LLMNotConfiguredError(
            "HUGGINGFACEHUB_API_TOKEN is not set. Copy .env.example to .env, "
            "add a free token from https://huggingface.co/settings/tokens, "
            "or set HF_BACKEND=local to run a model fully offline instead."
        )

    from langchain_huggingface import ChatHuggingFace, HuggingFaceEndpoint

    model = os.environ.get("HF_MODEL", DEFAULT_INFERENCE_API_MODEL)
    endpoint = HuggingFaceEndpoint(
        repo_id=model,
        task="text-generation",
        huggingfacehub_api_token=token,
        max_new_tokens=1024,
        # Hugging Face endpoints reject temperature=0; clamp to a small floor.
        temperature=max(temperature, 0.01),
        top_p=0.9,
        repetition_penalty=1.05,
    )
    return ChatHuggingFace(llm=endpoint)


def _build_local_chat_model(temperature: float):
    try:
        from langchain_huggingface import ChatHuggingFace, HuggingFacePipeline
    except ImportError as exc:
        raise LLMNotConfiguredError(
            "HF_BACKEND=local requires `transformers` + `torch`. Install them with "
            "`pip install -r requirements-local.txt`."
        ) from exc

    model = os.environ.get("HF_MODEL", DEFAULT_LOCAL_MODEL)
    pipeline = HuggingFacePipeline.from_model_id(
        model_id=model,
        task="text-generation",
        pipeline_kwargs={
            "max_new_tokens": 1024,
            "do_sample": temperature > 0,
            "temperature": max(temperature, 0.01),
            "repetition_penalty": 1.05,
        },
    )
    return ChatHuggingFace(llm=pipeline)


def call_llm(system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
    """Convenience helper: one system + one user message in, text out."""
    from langchain_core.messages import HumanMessage, SystemMessage

    llm = get_llm(temperature=temperature)
    response = llm.invoke(
        [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
    )
    return response.content
