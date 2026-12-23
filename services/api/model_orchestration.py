"""Provider-neutral model adapters and fallback orchestration."""
from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass
from typing import Any, Protocol

import httpx

logger = logging.getLogger("oriom7.models")


@dataclass(frozen=True)
class ModelResult:
    provider: str
    model: str
    text: str
    input_tokens: int | None
    output_tokens: int | None
    total_tokens: int | None
    estimated_cost_usd: float | None
    provider_request_id: str | None


class ModelProvider(Protocol):
    name: str
    model: str

    async def generate(self, prompt: str, instructions: str, max_output_tokens: int) -> ModelResult: ...


class ProviderUnavailable(Exception):
    pass


class ResponsesAPIProvider:
    """Adapter for the OpenAI Responses API-compatible provider contract."""

    def __init__(self, name: str, base_url: str, api_key: str, model: str,
                 input_rate: float | None = None, output_rate: float | None = None):
        self.name, self.base_url, self.api_key, self.model = name, base_url.rstrip("/"), api_key, model
        self.input_rate, self.output_rate = input_rate, output_rate

    async def generate(self, prompt: str, instructions: str, max_output_tokens: int) -> ModelResult:
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                response = await client.post(
                    f"{self.base_url}/responses",
                    headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                    json={"model": self.model, "instructions": instructions, "input": prompt,
                          "max_output_tokens": max_output_tokens, "stream": False, "store": False},
                )
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ProviderUnavailable(self.name) from exc

        if data.get("status") not in (None, "completed"):
            raise ProviderUnavailable(self.name)
        answer = data.get("output_text")
        if not isinstance(answer, str):
            chunks = [
                part.get("text", "")
                for item in data.get("output", []) if item.get("type") == "message"
                for part in item.get("content", []) if part.get("type") == "output_text"
            ]
            answer = "".join(chunks)
        if not answer or not answer.strip():
            raise ProviderUnavailable(self.name)

        usage = data.get("usage") or {}
        input_tokens, output_tokens = usage.get("input_tokens"), usage.get("output_tokens")
        total_tokens = usage.get("total_tokens")
        cost = None
        if isinstance(input_tokens, int) and isinstance(output_tokens, int) and self.input_rate is not None and self.output_rate is not None:
            cost = (input_tokens * self.input_rate + output_tokens * self.output_rate) / 1_000_000
        return ModelResult(
            self.name, str(data.get("model") or self.model), answer.strip(),
            input_tokens if isinstance(input_tokens, int) else None,
            output_tokens if isinstance(output_tokens, int) else None,
            total_tokens if isinstance(total_tokens, int) else None,
            cost, data.get("id"),
        )


class ModelOrchestrator:
    """Policy-aware router with ordered fallback across configured providers."""
    def __init__(self, providers: list[ModelProvider]):
        self.providers = providers

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        # Conservative approximation for routing only; provider usage remains authoritative.
        return max(1, (len(text) + 3) // 4)

    def rank_providers(self, prompt: str, instructions: str, max_output_tokens: int,
                       profile: str = "balanced", mode: str = "chat",
                       max_cost_usd: float | None = None,
                       privacy_tier: str = "standard") -> list[ModelProvider]:
        if profile not in {"economy", "balanced", "quality", "low_latency"}:
            profile = "balanced"
        estimated_input = self._estimate_tokens(prompt + instructions)
        estimated_output = max_output_tokens
        complexity = min(1.0, (estimated_input + estimated_output) / 12000)
        if mode in {"research", "coding"}: complexity = min(1.0, complexity + 0.25)
        if mode == "education": complexity = min(1.0, complexity + 0.10)

        scored=[]
        for index, provider in enumerate(self.providers):
            tier=getattr(provider,"quality_tier","standard")
            tier_score={"economy":0.55,"standard":0.75,"premium":1.0}.get(tier,0.75)
            input_rate=getattr(provider,"input_rate",None)
            output_rate=getattr(provider,"output_rate",None)
            known_cost=input_rate is not None and output_rate is not None
            estimated_cost=((estimated_input*input_rate+estimated_output*output_rate)/1_000_000
                            if known_cost else None)
            if max_cost_usd is not None and (estimated_cost is None or estimated_cost>max_cost_usd):
                continue
            if privacy_tier=="restricted" and not getattr(provider,"private_deployment",False):
                continue
            latency=getattr(provider,"latency_class","standard")
            latency_score={"fast":1.0,"standard":0.7,"slow":0.35}.get(latency,0.7)
            if profile=="economy":
                score=(0.75*(1.0 if known_cost else 0.25) + 0.25*tier_score
                       - (estimated_cost or 0)*1000)
            elif profile=="quality":
                score=0.75*tier_score+0.15*(1.0 if known_cost else 0.5)+0.10*latency_score
            elif profile=="low_latency":
                score=0.75*latency_score+0.15*tier_score+0.10*(1.0 if known_cost else 0.5)
            else:
                score=(0.45*tier_score+0.30*latency_score+0.25*(1.0 if known_cost else 0.5)
                       - (estimated_cost or 0)*100)
            # For simple requests, prefer economy-tier models; complex tasks favour stronger models.
            if complexity<0.25 and tier=="economy": score+=0.12
            if complexity>0.65 and tier=="premium": score+=0.18
            scored.append((score,index,provider))
        scored.sort(key=lambda item:(-item[0],item[1]))
        return [item[2] for item in scored]

    async def generate(self, prompt: str, instructions: str, max_output_tokens: int,
                       profile: str = "balanced", mode: str = "chat",
                       max_cost_usd: float | None = None,
                       privacy_tier: str = "standard") -> tuple[ModelResult, bool]:
        ordered=self.rank_providers(prompt,instructions,max_output_tokens,profile,mode,max_cost_usd,privacy_tier)
        if not ordered:
            raise ProviderUnavailable("No configured provider satisfies routing constraints")
        failures = []
        for index, provider in enumerate(ordered):
            started = time.perf_counter()
            try:
                result = await provider.generate(prompt, instructions, max_output_tokens)
                logger.info("model_request_completed", extra={
                    "event": "model_request_completed", "provider": result.provider, "model": result.model,
                    "input_tokens": result.input_tokens, "output_tokens": result.output_tokens,
                    "total_tokens": result.total_tokens, "estimated_cost_usd": result.estimated_cost_usd,
                    "latency_ms": round((time.perf_counter() - started) * 1000, 2), "fallback_used": index > 0,
                })
                return result, index > 0
            except ProviderUnavailable:
                failures.append(provider.name)
                logger.warning("model_provider_failed", extra={
                    "event": "model_provider_failed", "provider": provider.name, "model": provider.model,
                    "latency_ms": round((time.perf_counter() - started) * 1000, 2),
                })
        raise ProviderUnavailable("All configured providers failed: " + ", ".join(failures))


def _rate(env_name: str) -> float | None:
    try:
        value = os.getenv(env_name)
        return max(0.0, float(value)) if value else None
    except ValueError:
        return None


class ChatCompletionsAPIProvider(ResponsesAPIProvider):
    """Adapter for providers exposing the OpenAI Chat Completions contract."""

    async def generate(self, prompt: str, instructions: str, max_output_tokens: int) -> ModelResult:
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                    json={"model": self.model,
                          "messages": [{"role": "system", "content": instructions},
                                       {"role": "user", "content": prompt}],
                          "max_tokens": max_output_tokens, "stream": False},
                )
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ProviderUnavailable(self.name) from exc

        choices = data.get("choices") or []
        message = choices[0].get("message", {}) if choices else {}
        answer = message.get("content") if isinstance(message, dict) else None
        if isinstance(answer, list):
            answer = "".join(part.get("text", "") for part in answer if isinstance(part, dict))
        if not isinstance(answer, str) or not answer.strip():
            raise ProviderUnavailable(self.name)
        usage = data.get("usage") or {}
        input_tokens, output_tokens = usage.get("prompt_tokens"), usage.get("completion_tokens")
        total_tokens = usage.get("total_tokens")
        cost = None
        if isinstance(input_tokens, int) and isinstance(output_tokens, int) and self.input_rate is not None and self.output_rate is not None:
            cost = (input_tokens * self.input_rate + output_tokens * self.output_rate) / 1_000_000
        return ModelResult(
            self.name, str(data.get("model") or self.model), answer.strip(),
            input_tokens if isinstance(input_tokens, int) else None,
            output_tokens if isinstance(output_tokens, int) else None,
            total_tokens if isinstance(total_tokens, int) else None,
            cost, data.get("id"),
        )



class AnthropicMessagesProvider(ResponsesAPIProvider):
    """Native Anthropic Messages API adapter."""
    async def generate(self, prompt: str, instructions: str, max_output_tokens: int) -> ModelResult:
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    f"{self.base_url}/messages",
                    headers={"x-api-key": self.api_key, "anthropic-version": "2023-06-01",
                             "content-type": "application/json"},
                    json={"model": self.model, "system": instructions, "messages":[{"role":"user","content":prompt}],
                          "max_tokens":max_output_tokens},
                )
            response.raise_for_status()
            data=response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ProviderUnavailable(self.name) from exc
        blocks=data.get("content") or []
        answer="".join(x.get("text","") for x in blocks if x.get("type")=="text")
        if not answer.strip(): raise ProviderUnavailable(self.name)
        usage=data.get("usage") or {}
        it,ot=usage.get("input_tokens"),usage.get("output_tokens")
        cost=(it*self.input_rate+ot*self.output_rate)/1_000_000 if isinstance(it,int) and isinstance(ot,int) and self.input_rate is not None and self.output_rate is not None else None
        return ModelResult(self.name,str(data.get("model") or self.model),answer.strip(),it if isinstance(it,int) else None,ot if isinstance(ot,int) else None,(it+ot) if isinstance(it,int) and isinstance(ot,int) else None,cost,data.get("id"))


class GeminiGenerateContentProvider(ResponsesAPIProvider):
    """Native Google Gemini generateContent API adapter."""
    async def generate(self, prompt: str, instructions: str, max_output_tokens: int) -> ModelResult:
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response=await client.post(
                    f"{self.base_url}/models/{self.model}:generateContent",
                    headers={"x-goog-api-key":self.api_key},
                    json={"systemInstruction":{"parts":[{"text":instructions}]},
                          "contents":[{"role":"user","parts":[{"text":prompt}]}],
                          "generationConfig":{"maxOutputTokens":max_output_tokens}},
                )
            response.raise_for_status()
            data=response.json()
        except (httpx.HTTPError,ValueError) as exc:
            raise ProviderUnavailable(self.name) from exc
        candidates=data.get("candidates") or []
        parts=(candidates[0].get("content",{}).get("parts",[]) if candidates else [])
        answer="".join(x.get("text","") for x in parts if isinstance(x,dict))
        if not answer.strip(): raise ProviderUnavailable(self.name)
        usage=data.get("usageMetadata") or {}
        it,ot=usage.get("promptTokenCount"),usage.get("candidatesTokenCount")
        cost=(it*self.input_rate+ot*self.output_rate)/1_000_000 if isinstance(it,int) and isinstance(ot,int) and self.input_rate is not None and self.output_rate is not None else None
        return ModelResult(self.name,self.model,answer.strip(),it if isinstance(it,int) else None,ot if isinstance(ot,int) else None,usage.get("totalTokenCount") if isinstance(usage.get("totalTokenCount"),int) else None,cost,data.get("responseId"))


class BedrockClaudeProvider(ResponsesAPIProvider):
    """AWS Bedrock Converse API adapter for Anthropic Claude models."""
    def __init__(self,name:str,region:str,model:str,input_rate:float|None=None,output_rate:float|None=None):
        super().__init__(name,"", "aws-sdk",model,input_rate,output_rate)
        self.region=region

    async def generate(self,prompt:str,instructions:str,max_output_tokens:int)->ModelResult:
        try:
            import asyncio
            import boto3
            def invoke():
                client=boto3.client("bedrock-runtime",region_name=self.region)
                return client.converse(modelId=self.model,
                    system=[{"text":instructions}],
                    messages=[{"role":"user","content":[{"text":prompt}]}],
                    inferenceConfig={"maxTokens":max_output_tokens})
            data=await asyncio.to_thread(invoke)
        except Exception as exc:
            raise ProviderUnavailable(self.name) from exc
        blocks=data.get("output",{}).get("message",{}).get("content",[])
        answer="".join(x.get("text","") for x in blocks if isinstance(x,dict))
        if not answer.strip(): raise ProviderUnavailable(self.name)
        usage=data.get("usage") or {}
        it,ot=usage.get("inputTokens"),usage.get("outputTokens")
        cost=(it*self.input_rate+ot*self.output_rate)/1_000_000 if isinstance(it,int) and isinstance(ot,int) and self.input_rate is not None and self.output_rate is not None else None
        return ModelResult(self.name,self.model,answer.strip(),it if isinstance(it,int) else None,ot if isinstance(ot,int) else None,(it+ot) if isinstance(it,int) and isinstance(ot,int) else None,cost,None)


class VertexGeminiProvider(ResponsesAPIProvider):
    """Google Vertex AI Gemini adapter using Application Default Credentials."""
    def __init__(self,name:str,project:str,region:str,model:str,input_rate:float|None=None,output_rate:float|None=None):
        super().__init__(name,"","google-adc",model,input_rate,output_rate)
        self.project,self.region=project,region

    async def generate(self,prompt:str,instructions:str,max_output_tokens:int)->ModelResult:
        try:
            import asyncio
            import google.auth
            from google.auth.transport.requests import Request as GoogleAuthRequest
            def token_and_project():
                credentials,default_project=google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
                credentials.refresh(GoogleAuthRequest())
                return credentials.token,default_project
            token,default_project=await asyncio.to_thread(token_and_project)
            project=self.project or default_project
            if not project: raise ProviderUnavailable(self.name)
            endpoint=f"https://{self.region}-aiplatform.googleapis.com/v1/projects/{project}/locations/{self.region}/publishers/google/models/{self.model}:generateContent"
            async with httpx.AsyncClient(timeout=60.0) as client:
                response=await client.post(endpoint,headers={"Authorization":f"Bearer {token}","Content-Type":"application/json"},
                    json={"systemInstruction":{"parts":[{"text":instructions}]},
                          "contents":[{"role":"user","parts":[{"text":prompt}]}],
                          "generationConfig":{"maxOutputTokens":max_output_tokens}})
            response.raise_for_status()
            data=response.json()
        except ProviderUnavailable:
            raise
        except Exception as exc:
            raise ProviderUnavailable(self.name) from exc
        candidates=data.get("candidates") or []
        parts=candidates[0].get("content",{}).get("parts",[]) if candidates else []
        answer="".join(x.get("text","") for x in parts if isinstance(x,dict))
        if not answer.strip(): raise ProviderUnavailable(self.name)
        usage=data.get("usageMetadata") or {}
        it,ot=usage.get("promptTokenCount"),usage.get("candidatesTokenCount")
        cost=(it*self.input_rate+ot*self.output_rate)/1_000_000 if isinstance(it,int) and isinstance(ot,int) and self.input_rate is not None and self.output_rate is not None else None
        return ModelResult(self.name,self.model,answer.strip(),it if isinstance(it,int) else None,ot if isinstance(ot,int) else None,usage.get("totalTokenCount") if isinstance(usage.get("totalTokenCount"),int) else None,cost,None)


# OpenAI-compatible hosted and local inference endpoints. Provider-specific
# APIs (for example Anthropic Messages and Gemini generateContent) require
# dedicated adapters and are intentionally not treated as compatible here.
COMPATIBLE_PROVIDER_DEFAULTS: dict[str, str] = {
    "mistral": "https://api.mistral.ai/v1",
    "groq": "https://api.groq.com/openai/v1",
    "together_ai": "https://api.together.xyz/v1",
    "fireworks_ai": "https://api.fireworks.ai/inference/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "perplexity": "https://api.perplexity.ai",
    "nvidia_nim": "https://integrate.api.nvidia.com/v1",
    "ollama": "http://localhost:11434/v1",
    "deepinfra": "https://api.deepinfra.com/v1/openai",
    "cerebras": "https://api.cerebras.ai/v1",
    "novita_ai": "https://api.novita.ai/v3/openai",
    "cloudflare_workers_ai": "https://api.cloudflare.com/client/v4/accounts",
}


def _provider_env_name(provider: str, suffix: str) -> str:
    return f"ORIOM7_{provider.upper()}_{suffix}"


def build_orchestrator_from_env() -> ModelOrchestrator:
    """Register explicitly configured providers without assuming model IDs.

    OpenAI and DeepSeek retain their established environment variable names.
    Additional compatible providers are opt-in via ORIOM7_COMPATIBLE_PROVIDERS
    and each requires a key (except local Ollama) plus an explicit model ID.
    """
    configs: dict[str, dict[str, Any]] = {
        "openai": {"key": os.getenv("OPENAI_API_KEY"), "model": os.getenv("ORIOM7_OPENAI_MODEL"),
                   "url": os.getenv("ORIOM7_OPENAI_BASE_URL", "https://api.openai.com/v1"),
                   "in": _rate("ORIOM7_OPENAI_INPUT_USD_PER_MILLION"), "out": _rate("ORIOM7_OPENAI_OUTPUT_USD_PER_MILLION")},
        "deepseek": {"key": os.getenv("DEEPSEEK_API_KEY"), "model": os.getenv("ORIOM7_DEEPSEEK_MODEL"),
                     "url": os.getenv("ORIOM7_DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
                     "in": _rate("ORIOM7_DEEPSEEK_INPUT_USD_PER_MILLION"), "out": _rate("ORIOM7_DEEPSEEK_OUTPUT_USD_PER_MILLION")},
    }
    enabled = [item.strip().lower() for item in os.getenv("ORIOM7_COMPATIBLE_PROVIDERS", "").split(",") if item.strip()]
    # Native provider integrations use their own authentication and request contracts.
    native = [item.strip().lower() for item in os.getenv("ORIOM7_NATIVE_PROVIDERS", "").split(",") if item.strip()]
    native_names = []
    native_aliases = {"gemini":"google_ai","bedrock":"aws_bedrock","vertex":"google_vertex"}
    for requested_name in native:
        name = native_aliases.get(requested_name, requested_name)
        if name not in native_names: native_names.append(name)
        if name == "anthropic" and os.getenv("ANTHROPIC_API_KEY") and os.getenv("ORIOM7_ANTHROPIC_MODEL"):
            configs[name] = {"key":os.getenv("ANTHROPIC_API_KEY"),"model":os.getenv("ORIOM7_ANTHROPIC_MODEL"),
                "url":os.getenv("ORIOM7_ANTHROPIC_BASE_URL","https://api.anthropic.com/v1"),
                "in":_rate("ORIOM7_ANTHROPIC_INPUT_USD_PER_MILLION"),"out":_rate("ORIOM7_ANTHROPIC_OUTPUT_USD_PER_MILLION")}
        elif name == "google_ai" and os.getenv("GOOGLE_API_KEY") and os.getenv("ORIOM7_GOOGLE_AI_MODEL"):
            configs[name] = {"key":os.getenv("GOOGLE_API_KEY"),"model":os.getenv("ORIOM7_GOOGLE_AI_MODEL"),
                "url":os.getenv("ORIOM7_GOOGLE_AI_BASE_URL","https://generativelanguage.googleapis.com/v1beta"),
                "in":_rate("ORIOM7_GOOGLE_AI_INPUT_USD_PER_MILLION"),"out":_rate("ORIOM7_GOOGLE_AI_OUTPUT_USD_PER_MILLION")}
        elif name == "aws_bedrock" and os.getenv("ORIOM7_AWS_BEDROCK_MODEL"):
            configs[name] = {"key":"aws-sdk","model":os.getenv("ORIOM7_AWS_BEDROCK_MODEL"),
                "url":os.getenv("AWS_REGION","us-east-1"),"in":_rate("ORIOM7_AWS_BEDROCK_INPUT_USD_PER_MILLION"),
                "out":_rate("ORIOM7_AWS_BEDROCK_OUTPUT_USD_PER_MILLION")}
        elif name == "google_vertex" and os.getenv("ORIOM7_GOOGLE_VERTEX_MODEL"):
            configs[name] = {"key":"google-adc","model":os.getenv("ORIOM7_GOOGLE_VERTEX_MODEL"),
                "url":os.getenv("GOOGLE_CLOUD_LOCATION","us-central1"),"project":os.getenv("GOOGLE_CLOUD_PROJECT"),
                "in":_rate("ORIOM7_GOOGLE_VERTEX_INPUT_USD_PER_MILLION"),"out":_rate("ORIOM7_GOOGLE_VERTEX_OUTPUT_USD_PER_MILLION")}
        else:
            logger.warning("native_provider_not_configured",extra={"provider":name})
    for name in enabled:
        if name not in COMPATIBLE_PROVIDER_DEFAULTS:
            logger.warning("unknown_compatible_provider", extra={"provider": name})
            continue
        configs[name] = {
            "key": os.getenv(_provider_env_name(name, "API_KEY")) or ("local" if name == "ollama" else None),
            "model": os.getenv(_provider_env_name(name, "MODEL")),
            "url": os.getenv(_provider_env_name(name, "BASE_URL"), COMPATIBLE_PROVIDER_DEFAULTS[name]),
            "in": _rate(_provider_env_name(name, "INPUT_USD_PER_MILLION")),
            "out": _rate(_provider_env_name(name, "OUTPUT_USD_PER_MILLION")),
        }

    preferred = [os.getenv("ORIOM7_MODEL_PRIMARY", "openai").lower(),
                 os.getenv("ORIOM7_MODEL_FALLBACK", "deepseek").lower(), "openai", "deepseek", *native_names, *enabled]
    providers: list[ModelProvider] = []
    for name in dict.fromkeys(preferred):
        cfg = configs.get(name)
        if cfg and cfg["key"] and cfg["model"]:
            if name == "anthropic":
                provider=AnthropicMessagesProvider(name,cfg["url"],cfg["key"],cfg["model"],cfg["in"],cfg["out"])
            elif name == "google_ai":
                provider=GeminiGenerateContentProvider(name,cfg["url"],cfg["key"],cfg["model"],cfg["in"],cfg["out"])
            elif name == "aws_bedrock":
                provider=BedrockClaudeProvider(name,cfg["url"],cfg["model"],cfg["in"],cfg["out"])
            elif name == "google_vertex":
                provider=VertexGeminiProvider(name,cfg.get("project"),cfg["url"],cfg["model"],cfg["in"],cfg["out"])
            else:
                adapter = ResponsesAPIProvider if name in {"openai", "deepseek"} else ChatCompletionsAPIProvider
                provider=adapter(name,cfg["url"],cfg["key"],cfg["model"],cfg["in"],cfg["out"])
            provider.quality_tier = os.getenv(_provider_env_name(name, "QUALITY_TIER"), "standard").lower()
            provider.latency_class = os.getenv(_provider_env_name(name, "LATENCY_CLASS"), "standard").lower()
            provider.private_deployment = os.getenv(_provider_env_name(name, "PRIVATE_DEPLOYMENT"), "false").lower() == "true"
            providers.append(provider)
    return ModelOrchestrator(providers)
