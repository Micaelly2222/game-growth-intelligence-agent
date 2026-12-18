"""Uma interface pequena para o modelo, com versão local (Ollama) e versão Claude."""

import json
import os
from dataclasses import dataclass, field
from typing import Any, Protocol


class LLMError(RuntimeError):
    pass


MAX_OUTPUT = 1_800


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: dict
    call_id: str = ""


@dataclass(frozen=True)
class Reply:
    text: str
    tool_calls: tuple[ToolCall, ...] = ()
    input_tokens: int = 0
    output_tokens: int = 0
    # Mensagem original do provedor, devolvida sem mudanças na chamada seguinte.
    raw: Any = None


@dataclass
class Conversation:
    """Histórico neutro. Cada adaptador converte para o formato do seu provedor."""

    system: str
    entries: list[tuple[str, Any]] = field(default_factory=list)

    def user(self, text: str) -> None:
        self.entries.append(("user", text))

    def assistant(self, reply: Reply) -> None:
        self.entries.append(("assistant", reply))

    def tool_results(self, results: list[tuple[ToolCall, str]]) -> None:
        self.entries.append(("tools", results))


class LLM(Protocol):
    name: str

    def ask(
        self,
        conversation: Conversation,
        tools: list[dict] | None = None,
        schema: dict | None = None,
        retry: bool = False,
    ) -> Reply: ...


class OllamaLLM:
    def __init__(self, model: str = "qwen3:8b", client: Any = None, context: int = 8_192):
        if client is None:
            import ollama

            client = ollama.Client(host=os.getenv("OLLAMA_HOST"), timeout=300)
        self.name = model
        self._client = client
        self._context = context

    def ask(self, conversation, tools=None, schema=None, retry=False) -> Reply:
        messages = [{"role": "system", "content": conversation.system}]
        for kind, value in conversation.entries:
            if kind == "user":
                messages.append({"role": "user", "content": value})
            elif kind == "assistant":
                messages.append(value.raw)
            else:
                messages += [
                    {"role": "tool", "tool_name": call.name, "content": text}
                    for call, text in value
                ]
        try:
            response = self._client.chat(
                model=self.name,
                messages=messages,
                tools=[{"type": "function", "function": t} for t in tools or []] or None,
                format=schema,
                think=False,
                # O limite evita que o modelo pequeno fique preso repetindo o mesmo texto.
                options={
                    # Com temperatura zero, a segunda tentativa sai idêntica à primeira.
                    "temperature": 0.5 if retry else 0,
                    "seed": 7,
                    "num_ctx": self._context,
                    "num_predict": MAX_OUTPUT,
                },
            )
        except Exception as exc:
            raise LLMError(f"{type(exc).__name__}: {exc}") from exc

        message = response["message"]
        calls = tuple(
            ToolCall(c["function"]["name"], dict(c["function"]["arguments"]), str(i))
            for i, c in enumerate(message.get("tool_calls") or [])
        )
        raw = {"role": "assistant", "content": message.get("content") or ""}
        if calls:
            raw["tool_calls"] = [
                {"function": {"name": c.name, "arguments": c.arguments}} for c in calls
            ]
        return Reply(
            raw["content"],
            calls,
            response.get("prompt_eval_count") or 0,
            response.get("eval_count") or 0,
            raw,
        )


class ClaudeLLM:
    """Opção paga. Precisa de `pip install -e ".[claude]"` e de uma credencial da API."""

    def __init__(self, model: str = "claude-opus-5-5", client: Any = None, effort: str = "low"):
        if client is None:
            import anthropic

            client = anthropic.Anthropic()
        self.name = model
        self._client = client
        self._effort = effort

    def ask(self, conversation, tools=None, schema=None, retry=False) -> Reply:
        messages = []
        for kind, value in conversation.entries:
            if kind == "user":
                messages.append({"role": "user", "content": value})
            elif kind == "assistant":
                messages.append({"role": "assistant", "content": value.raw})
            else:
                messages.append(
                    {
                        "role": "user",
                        "content": [
                            {"type": "tool_result", "tool_use_id": call.call_id, "content": text}
                            for call, text in value
                        ],
                    }
                )
        output_config: dict[str, Any] = {"effort": self._effort}
        if schema:
            output_config["format"] = {"type": "json_schema", "schema": _without_sizes(schema)}
        request: dict[str, Any] = {
            "model": self.name,
            "max_tokens": 16_000,
            "system": conversation.system,
            "messages": messages,
            "output_config": output_config,
        }
        if tools:
            request["tools"] = [
                {
                    "name": t["name"],
                    "description": t["description"],
                    "input_schema": t["parameters"],
                    "strict": True,
                }
                for t in tools
            ]
        try:
            response = self._client.messages.create(**request)
        except Exception as exc:
            raise LLMError(f"{type(exc).__name__}: {exc}") from exc
        if response.stop_reason in ("refusal", "max_tokens"):
            raise LLMError(f"resposta incompleta: {response.stop_reason}")

        return Reply(
            "".join(b.text for b in response.content if b.type == "text"),
            tuple(
                ToolCall(b.name, dict(b.input), b.id)
                for b in response.content
                if b.type == "tool_use"
            ),
            response.usage.input_tokens,
            response.usage.output_tokens,
            response.content,
        )


SIZE_LIMITS = ("minItems", "maxItems", "maxLength")


def _without_sizes(schema: Any) -> Any:
    """A API do Claude recusa limites de tamanho. Eles são conferidos depois."""
    if isinstance(schema, dict):
        return {k: _without_sizes(v) for k, v in schema.items() if k not in SIZE_LIMITS}
    if isinstance(schema, list):
        return [_without_sizes(v) for v in schema]
    return schema


def build_llm(provider: str, model: str | None = None) -> LLM:
    options = {"model": model} if model else {}
    if provider == "claude":
        return ClaudeLLM(**options)
    if provider == "ollama":
        return OllamaLLM(**options)
    raise ValueError(f"provedor desconhecido: {provider}")


def parse_json(text: str) -> dict:
    try:
        value = json.loads(text)
    except ValueError as exc:
        raise LLMError("o modelo não devolveu JSON válido") from exc
    if not isinstance(value, dict):
        raise LLMError("o modelo não devolveu um objeto JSON")
    return value
