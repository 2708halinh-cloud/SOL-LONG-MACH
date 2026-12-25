#!/usr/bin/env python3
"""Allowlisted adapter runner. It never opens an unrestricted shell."""
from __future__ import annotations

import asyncio
import inspect
import time
import uuid
from typing import Any, Awaitable, Callable


class ToolDenied(RuntimeError):
    pass


class ToolUnavailable(RuntimeError):
    pass


class ToolRunner:
    def __init__(
        self,
        *,
        allowed_tools: list[str],
        adapters: dict[str, Callable[..., Any]] | None = None,
        max_concurrency: int = 4,
        timeout_sec: int = 120,
    ) -> None:
        self.allowed = frozenset(allowed_tools)
        self.adapters = dict(adapters or {})
        self.timeout_sec = max(1, int(timeout_sec))
        self._semaphore = asyncio.Semaphore(max(1, min(16, int(max_concurrency))))

    async def invoke(self, tool_name: str, **kwargs: Any) -> dict[str, Any]:
        if tool_name not in self.allowed:
            raise ToolDenied("TOOL_NOT_IN_BIOS_ALLOWLIST:" + tool_name)
        if "shell" in tool_name.casefold() or tool_name.casefold().endswith(".exec"):
            raise ToolDenied("UNRESTRICTED_SHELL_IS_DISABLED")
        adapter = self.adapters.get(tool_name)
        if adapter is None:
            raise ToolUnavailable("TOOL_ADAPTER_NOT_REGISTERED:" + tool_name)
        call_id = str(uuid.uuid4())
        started = time.monotonic()
        async with self._semaphore:
            try:
                result = adapter(**kwargs)
                if inspect.isawaitable(result):
                    result = await asyncio.wait_for(result, timeout=self.timeout_sec)
                elapsed_ms = round((time.monotonic() - started) * 1000)
                return {
                    "status": "PASS",
                    "tool": tool_name,
                    "call_id": call_id,
                    "elapsed_ms": elapsed_ms,
                    "result": result,
                }
            except asyncio.TimeoutError as error:
                raise TimeoutError("TOOL_TIMEOUT:" + tool_name) from error
            except Exception as error:
                raise RuntimeError(
                    "TOOL_EXECUTION_FAILED:" + tool_name + ":" + type(error).__name__ + ":" + str(error)
                ) from error

    def register(self, tool_name: str, adapter: Callable[..., Any]) -> None:
        if tool_name not in self.allowed:
            raise ToolDenied("TOOL_NOT_IN_BIOS_ALLOWLIST:" + tool_name)
        if not callable(adapter):
            raise TypeError("adapter_must_be_callable")
        self.adapters[tool_name] = adapter
