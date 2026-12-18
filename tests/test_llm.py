from types import SimpleNamespace as Obj

import pytest

from game_growth.agent import TOOLS
from game_growth.llm import ClaudeLLM, Conversation, LLMError, OllamaLLM, build_llm


class Recorder:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests = []

    def __call__(self, **request):
        self.requests.append(request)
        return self.responses.pop(0)


def test_ollama_tool_round_trip():
    chat = Recorder(
        {
            "message": {
                "content": "",
                "tool_calls": [
                    {"function": {"name": "search_sources", "arguments": {"query": "x"}}}
                ],
            },
            "prompt_eval_count": 7,
            "eval_count": 3,
        },
        {"message": {"content": "{}"}},
    )
    llm = OllamaLLM(client=Obj(chat=chat))
    conversation = Conversation("rules")
    conversation.user("go")
    reply = llm.ask(conversation, tools=TOOLS)
    assert (reply.tool_calls[0].arguments, reply.input_tokens) == ({"query": "x"}, 7)

    conversation.assistant(reply)
    conversation.tool_results([(reply.tool_calls[0], "found")])
    llm.ask(conversation, schema={"type": "object"})
    assert [m["role"] for m in chat.requests[1]["messages"]] == [
        "system",
        "user",
        "assistant",
        "tool",
    ]
    assert chat.requests[1]["format"] == {"type": "object"}


def claude_response(content, stop_reason="end_turn"):
    usage = Obj(input_tokens=5, output_tokens=2)
    return Obj(content=content, stop_reason=stop_reason, usage=usage)


def test_claude_request_returns_blocks_unchanged():
    blocks = [
        Obj(type="thinking", thinking=""),
        Obj(type="tool_use", id="t1", name="search_sources", input={"query": "x"}),
    ]
    create = Recorder(
        claude_response(blocks, "tool_use"), claude_response([Obj(type="text", text="{}")])
    )
    llm = ClaudeLLM(client=Obj(messages=Obj(create=create)))
    conversation = Conversation("rules")
    conversation.user("go")
    reply = llm.ask(conversation, tools=TOOLS)
    conversation.assistant(reply)
    conversation.tool_results([(reply.tool_calls[0], "found")])
    assert llm.ask(conversation, schema={"type": "array", "minItems": 3}).text == "{}"

    second = create.requests[1]
    assert second["messages"][1]["content"] is blocks
    assert second["messages"][2]["content"][0]["tool_use_id"] == "t1"
    assert second["output_config"]["format"] == {
        "type": "json_schema",
        "schema": {"type": "array"},
    }
    assert "tool_choice" not in second


@pytest.mark.parametrize("reason", ["refusal", "max_tokens"])
def test_claude_incomplete_answer_is_an_error(reason):
    llm = ClaudeLLM(client=Obj(messages=Obj(create=Recorder(claude_response([], reason)))))
    conversation = Conversation("rules")
    conversation.user("go")
    with pytest.raises(LLMError, match=reason):
        llm.ask(conversation)


def test_unknown_provider():
    with pytest.raises(ValueError):
        build_llm("other")
