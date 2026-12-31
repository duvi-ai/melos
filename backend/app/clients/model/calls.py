import asyncio
import json
from collections.abc import AsyncGenerator
from contextlib import aclosing
from typing import Any, cast

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    AIMessageChunk,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
    message_chunk_to_message,
)
from pydantic import BaseModel

from app.clients.model.errors import FAILED, CutOff, Refused, Unfit
from app.clients.model.types import (
    Answer,
    Found,
    FromModel,
    FromPerson,
    FromTool,
    Message,
    Reply,
    Rules,
    Source,
    Thought,
    Tool,
    ToolCall,
    Usage,
)
from app.jobs.errors import Outside

CUT_OFF = {"length", "context_exceeded"}
REFUSED = {"refusal", "content_filter"}
BROKEN = {"error"}
BYTES_PER_TOKEN = 3
UNREADABLE = "The input isn't valid JSON"
TRIES = 2


def _write_text(text: str, cache_mark: dict[str, Any] | None) -> Any:
    return [{"type": "text", "text": text, **cache_mark}] if cache_mark else text


def to_langchain(message: Message, cache_mark: dict[str, Any] | None) -> BaseMessage:
    match message:
        case Rules(text):
            return SystemMessage(_write_text(text, cache_mark))
        case FromPerson(text, ends_reused):
            return HumanMessage(_write_text(text, cache_mark if ends_reused else None))
        case FromTool(call_id, text):
            return ToolMessage(text, tool_call_id=call_id)
        case FromModel(text, tool_calls, original):
            return original or AIMessage(
                text,
                tool_calls=[
                    {"id": call.id, "name": call.name, "args": call.arguments}
                    for call in tool_calls
                ],
            )


def _to_schema(tool: Tool) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description,
            "parameters": tool.input.model_json_schema(),
        },
    }


def _read_usage(message: AIMessage) -> Usage:
    counted = message.usage_metadata
    if counted is None:
        return Usage()
    details = cast("dict[str, int | None]", counted.get("input_token_details") or {})
    written = [
        details[key]
        for key in ("cache_creation", "ephemeral_5m_input_tokens", "ephemeral_1h_input_tokens")
        if details.get(key) is not None
    ]
    return Usage(
        input_tokens=counted["input_tokens"],
        cached_tokens=details.get("cache_read"),
        cache_write_tokens=sum(count or 0 for count in written) if written else None,
        output_tokens=counted["output_tokens"],
    )


def _check_ending(message: AIMessage, usage: Usage) -> None:
    details = message.response_metadata
    ending = (
        details.get("normalized_finish_reason")
        or details.get("finish_reason")
        or details.get("done_reason")
    )
    if ending in CUT_OFF:
        raise CutOff("The model reached its length limit before it was done", usage)
    if ending in REFUSED or message.additional_kwargs.get("refusal"):
        raise Refused("The model refused to answer", usage)
    if ending is None or ending in BROKEN:
        raise Outside(FAILED)


def _without_null(arguments: dict[str, Any]) -> dict[str, Any]:
    return json.loads(json.dumps(arguments).replace("\\u0000", ""))


def _to_reply(message: AIMessage) -> Reply:
    usage = _read_usage(message)
    _check_ending(message, usage)
    calls = [
        ToolCall(id=call["id"] or "", name=call["name"], arguments=_without_null(call["args"]))
        for call in message.tool_calls
    ]
    calls += [
        ToolCall(
            id=call["id"] or "",
            name=call["name"] or "",
            arguments={},
            problem=call["error"] or UNREADABLE,
        )
        for call in message.invalid_tool_calls
    ]
    text = message.text.replace("\x00", "")
    if not calls and not text.strip():
        raise Unfit("The model answered with nothing", usage)
    original = None if message.invalid_tool_calls else message
    return Reply(FromModel(text, calls, original=original), usage)


def estimate_tokens(messages: list[Message], schemas: list[type[BaseModel]]) -> int:
    texts = [message.text for message in messages]
    texts += [
        json.dumps(call.arguments)
        for message in messages
        if isinstance(message, FromModel)
        for call in message.tool_calls
    ]
    texts += [json.dumps(schema.model_json_schema()) for schema in schemas]
    return sum(len(text.encode()) for text in texts) // BYTES_PER_TOKEN


async def stream(
    model: BaseChatModel,
    messages: list[BaseMessage],
    tools: list[Tool],
    *,
    choice: Any,
    seconds: int,
) -> AsyncGenerator[str | Thought | Reply]:
    ready = (
        model.bind_tools([_to_schema(tool) for tool in tools], tool_choice=choice)
        if tools
        else model
    )
    chunks = cast("AsyncGenerator[AIMessageChunk]", ready.astream(messages))
    whole: AIMessageChunk | None = None
    deadline = asyncio.get_running_loop().time() + seconds
    async with aclosing(chunks):
        while True:
            async with asyncio.timeout_at(deadline):
                chunk = await anext(chunks, None)
            if chunk is None:
                break
            whole = chunk if whole is None else whole + chunk
            thought = "".join(
                block.get("reasoning", "")
                for block in chunk.content_blocks
                if block["type"] == "reasoning"
            )
            if thought:
                yield Thought(thought)
            if chunk.text:
                yield str(chunk.text)
    if whole is None:
        raise Outside(FAILED)
    yield _to_reply(cast("AIMessage", message_chunk_to_message(whole)))


def _list_sources(message: AIMessage) -> list[Source]:
    cited = [
        (mark.get("url"), mark.get("title"))
        for block in message.content_blocks
        if block["type"] == "text"
        for mark in block.get("annotations", [])
        if mark["type"] == "citation"
    ]
    titles = {url: title or url for url, title in cited if url}
    return [Source(url, title) for url, title in titles.items()]


async def search(
    model: BaseChatModel, messages: list[BaseMessage], tools: list[dict[str, Any]], *, seconds: int
) -> tuple[AIMessage, Found]:
    async with asyncio.timeout(seconds):
        message = cast("AIMessage", await model.bind_tools(tools).ainvoke(messages))
    reply = _to_reply(message)
    return message, Found(reply.message.text, _list_sources(message), "", reply.usage)


async def answer[T: BaseModel](
    model: BaseChatModel, messages: list[BaseMessage], schema: type[T], *, seconds: int
) -> Answer[T]:
    ready = model.with_structured_output(schema, method="json_schema", include_raw=True)
    sent = list(messages)
    usage = Usage()
    async with asyncio.timeout(seconds):
        for _ in range(TRIES):
            result = cast("dict[str, Any]", await ready.ainvoke(sent))
            raw = cast("AIMessage", result["raw"])
            usage += _read_usage(raw)
            _check_ending(raw, usage)
            if isinstance(result["parsed"], schema):
                return Answer(result["parsed"], usage)
            problem = result["parsing_error"] or "it is empty"
            sent += [raw, HumanMessage(f"That answer can't be used: {problem}\nAnswer once more.")]
    raise Unfit("The model's answer didn't have the right form, twice", usage)
