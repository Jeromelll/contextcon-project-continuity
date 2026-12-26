"""Minimal Meko client for the Project Continuity demo.

Stdlib only (no third-party dependencies). Two interchangeable backends expose
the same method names and return shapes:

* ``MekoMCP``      - live Meko Cloud over the streamable-HTTP MCP endpoint
                     (``https://mcp.mekodata.ai/mcp``) plus the Datapack REST API.
* ``MockMeko``     - offline, deterministic stand-in with the same shapes, so the
                     demo and its tests run without an account or network.

Credentials never get printed or written to disk: the live backend reads the key
from ``MEKO_API_KEY`` (or an explicit constructor argument) only.

Reference: https://docs.mekodata.ai/reference/mcp-server/
"""

from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import re
import time
import urllib.error
import urllib.request
import uuid
from typing import Any, Dict, Iterable, List, Optional

MCP_URL = "https://mcp.mekodata.ai/mcp"
REST_BASE = "https://api.mekodata.ai/api/v1"
USER_AGENT = "project-continuity/0.1 (contextcon demo)"

DEFAULT_MCP_URL = MCP_URL
DEFAULT_REST_BASE = REST_BASE


class MekoError(RuntimeError):
    """Raised when Meko (or the mock) reports a failure."""


# --------------------------------------------------------------------------- #
# helpers shared by both backends
# --------------------------------------------------------------------------- #
def _parse_tool_payload(tool_result: Dict[str, Any]) -> Any:
    """Turn an MCP ``tools/call`` result into a Python object.

    Meko returns the tool payload as JSON inside text content blocks. Some tools
    append prose; we take the first block that parses as JSON and fall back to a
    ``{"text": ...}`` wrapper otherwise.
    """
    if tool_result.get("isError"):
        raise MekoError(f"tool error: {json.dumps(tool_result)[:400]}")
    blocks = [c.get("text", "") for c in tool_result.get("content", []) if c.get("type") == "text"]
    for block in blocks:
        try:
            return json.loads(block)
        except (TypeError, ValueError):
            continue
    if tool_result.get("structuredContent") is not None:
        return tool_result["structuredContent"]
    return {"text": "\n".join(b for b in blocks if b)}


def _sse_json(raw: str) -> Dict[str, Any]:
    """Extract the JSON-RPC message from an ``text/event-stream`` body."""
    for line in reversed(raw.splitlines()):
        if line.startswith("data:"):
            try:
                return json.loads(line[5:].strip())
            except ValueError:
                continue
    return json.loads(raw)


_TOKEN_RE = re.compile(r"[a-z0-9_]+")


def _tokens(text: str) -> List[str]:
    return _TOKEN_RE.findall(text.lower())


def estimate_tokens(text: str) -> int:
    """Rough token estimate (4 characters per token). Used for honest, labelled
    budgeting only - it is not a provider token count."""
    return max(1, math.ceil(len(text) / 4))


# --------------------------------------------------------------------------- #
# live backend
# --------------------------------------------------------------------------- #
class MekoMCP:
    """Live Meko Cloud client: MCP tools over HTTP plus datapack REST calls."""

    live = True

    def __init__(self, api_key: Optional[str] = None, mcp_url: str = MCP_URL,
                 rest_base: str = REST_BASE, user_agent: str = USER_AGENT,
                 timeout: int = 40) -> None:
        key = api_key or os.environ.get("MEKO_API_KEY")
        if not key:
            raise MekoError("MEKO_API_KEY is not set; export it or use --backend mock")
        self._key = key
        self.mcp_url = mcp_url
        self.rest_base = rest_base
        self.user_agent = user_agent
        self.timeout = timeout
        self._rpc_id = 0
        self.call_log: List[str] = []

    # -- transport ---------------------------------------------------------- #
    def _headers(self, extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self._key}",
            "User-Agent": self.user_agent,
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if extra:
            headers.update(extra)
        return headers

    def _rpc(self, method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        self._rpc_id += 1
        body: Dict[str, Any] = {"jsonrpc": "2.0", "method": method, "id": self._rpc_id}
        if params is not None:
            body["params"] = params
        request = urllib.request.Request(self.mcp_url, data=json.dumps(body).encode(),
                                         headers=self._headers(), method="POST")
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                raw = response.read().decode()
        except urllib.error.HTTPError as exc:  # noqa: PERF203 - explicit error path
            detail = exc.read().decode()[:400]
            raise MekoError(f"MCP HTTP {exc.code}: {detail}") from exc
        message = _sse_json(raw)
        if "error" in message:
            raise MekoError(f"MCP error: {json.dumps(message['error'])[:400]}")
        return message.get("result", {})

    def call(self, name: str, arguments: Dict[str, Any]) -> Any:
        """Invoke one MCP tool and return its parsed payload."""
        self.call_log.append(name)
        result = self._rpc("tools/call", {"name": name, "arguments": arguments})
        return _parse_tool_payload(result)

    def list_tools(self) -> List[str]:
        return sorted(t["name"] for t in self._rpc("tools/list", {}).get("tools", []))

    def _rest(self, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Any:
        request = urllib.request.Request(
            self.rest_base + path,
            data=json.dumps(body).encode() if body is not None else None,
            headers=self._headers(), method=method)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                raw = response.read().decode()
        except urllib.error.HTTPError as exc:
            raise MekoError(f"REST {method} {path} HTTP {exc.code}: {exc.read().decode()[:400]}") from exc
        return json.loads(raw) if raw else {}

    # -- datapacks ---------------------------------------------------------- #
    def datapack_list(self, query: str = "") -> Dict[str, Any]:
        payload = self._rest("GET", "/datapacks")
        rows = payload.get("data", []) if isinstance(payload, dict) else payload
        if query:
            rows = [r for r in rows if query.lower() in r.get("datapack_name", "").lower()]
        return {"datapacks": rows}

    def datapack_create(self, name: str, description: str = "") -> Dict[str, Any]:
        payload = self._rest("POST", "/datapacks", {"name": name, "description": description})
        data = payload.get("data", {})
        return {"datapack_id": data.get("datapack_id"), "name": data.get("name", name)}

    def ensure_datapack(self, name: str, description: str = "") -> str:
        rows = self.datapack_list(name).get("datapacks", [])
        for row in rows:
            if row.get("datapack_name") == name and row.get("grant") == "owner":
                return row["datapack_id"]
        return self.datapack_create(name, description)["datapack_id"]

    # -- conversations ------------------------------------------------------ #
    def conversation_create(self, agent_id: str, session_id: str, title: str = "",
                           metadata: Optional[Dict[str, Any]] = None,
                           datapack_id: Optional[str] = None) -> Dict[str, Any]:
        args: Dict[str, Any] = {"agent_id": agent_id, "session_id": session_id, "title": title}
        if metadata:
            args["metadata"] = json.dumps(metadata)
        if datapack_id:
            args["datapack_id"] = datapack_id
        return self.call("conversation_create", args)

    def conversation_add_message(self, conversation_id: str, input_: str, output: str,
                                 agent_id: Optional[str] = None, reasoning: Optional[str] = None,
                                 plan: Optional[List[str]] = None,
                                 metadata: Optional[Dict[str, Any]] = None,
                                 seed: Optional[str] = None,
                                 datapack_id: Optional[str] = None) -> Dict[str, Any]:
        args: Dict[str, Any] = {"conversation_id": conversation_id, "input": input_,
                                "output": output}
        if agent_id:
            args["agent_id"] = agent_id
        if reasoning:
            args["reasoning"] = reasoning
        if plan:
            args["plan"] = plan
        if metadata:
            args["metadata"] = json.dumps(metadata)
        if seed:
            args["seed"] = seed
        if datapack_id:
            args["datapack_id"] = datapack_id
        return self.call("conversation_add_message", args)

    def track_token_usage(self, conversation_id: str, name: str, input_tokens: int,
                          output_tokens: int, model: Optional[str] = None,
                          message_id: Optional[str] = None,
                          datapack_id: Optional[str] = None) -> Dict[str, Any]:
        args: Dict[str, Any] = {"conversation_id": conversation_id, "name": name,
                                "input_tokens": int(input_tokens),
                                "output_tokens": int(output_tokens),
                                "total_tokens": int(input_tokens) + int(output_tokens)}
        if model:
            args["model"] = model
        if message_id:
            args["message_id"] = message_id
        if datapack_id:
            args["datapack_id"] = datapack_id
        return self.call("track_token_usage", args)

    # -- memory ------------------------------------------------------------- #
    def memory_add(self, text: str, conversation_id: str, agent_id: Optional[str] = None,
                   metadata: Optional[Dict[str, Any]] = None,
                   datapack_id: Optional[str] = None) -> Dict[str, Any]:
        args: Dict[str, Any] = {"text": text, "conversation_id": conversation_id}
        if agent_id:
            args["agent_id"] = agent_id
        if metadata:
            args["metadata"] = json.dumps(metadata)
        if datapack_id:
            args["datapack_id"] = datapack_id
        return self.call("memory_add", args)

    def memory_get_all(self, conversation_id: str, datapack_id: Optional[str] = None,
                       agent_id: Optional[str] = None, page: int = 1,
                       page_size: int = 100) -> Dict[str, Any]:
        args: Dict[str, Any] = {"conversation_id": conversation_id, "page": page,
                                "page_size": page_size}
        if datapack_id:
            args["datapack_id"] = datapack_id
        if agent_id:
            args["agent_id"] = agent_id
        return self.call("memory_get_all", args)

    def list_memory_texts(self, conversation_id: str, datapack_id: Optional[str] = None) -> List[str]:
        """Every stored memory text in the datapack (paged, newest first)."""
        texts: List[str] = []
        page = 1
        while page <= 20:
            payload = self.memory_get_all(conversation_id, datapack_id=datapack_id, page=page)
            rows = payload.get("memories") or payload.get("results") or []
            for row in rows:
                text = row.get("memory") or row.get("data") or row.get("text") or ""
                if text:
                    texts.append(text)
            total_pages = payload.get("total_pages") or 1
            if page >= int(total_pages) or not rows:
                break
            page += 1
        return texts

    # -- search ------------------------------------------------------------- #
    def context_search(self, query: str, conversation_id: str,
                       datapack_id: Optional[str] = None, agent_id: Optional[str] = None,
                       limit: int = 5, force_source: str = "auto") -> Dict[str, Any]:
        args: Dict[str, Any] = {"query": query, "conversation_id": conversation_id,
                                "limit": limit, "force_source": force_source}
        if datapack_id:
            args["datapack_id"] = datapack_id
        if agent_id:
            args["agent_id"] = agent_id
        return self.call("context_search", args)

    def knowledgebase_search(self, query: str, conversation_id: str, datapack_id: str,
                             agent_id: Optional[str] = None, limit: int = 5) -> Dict[str, Any]:
        args: Dict[str, Any] = {"query": query, "conversation_id": conversation_id,
                                "datapack_id": datapack_id, "limit": limit}
        if agent_id:
            args["agent_id"] = agent_id
        return self.call("knowledgebase_search", args)

    # -- knowledge base upload ---------------------------------------------- #
    def knowledgebase_upload_document(self, filename: str, content: bytes,
                                      conversation_id: str, datapack_id: Optional[str] = None,
                                      agent_id: Optional[str] = None,
                                      poll_seconds: int = 60) -> Dict[str, Any]:
        """Request an S3 POST ticket, upload the bytes, then poll indexing status."""
        args = {
            "filename": filename,
            "size": len(content),
            "content_hash": hashlib.sha256(content).hexdigest(),
            "conversation_id": conversation_id,
            "content_head_base64": base64.b64encode(content[:3072]).decode(),
        }
        if datapack_id:
            args["datapack_id"] = datapack_id
        if agent_id:
            args["agent_id"] = agent_id
        ticket = self.call("knowledgebase_upload_document", args)
        if ticket.get("already_uploaded"):
            return {"already_uploaded": True, "ticket": ticket}
        url = ticket.get("url") or ticket.get("upload_url")
        fields = ticket.get("fields") or {}
        if url:
            boundary = "----meko" + uuid.uuid4().hex
            parts: List[bytes] = []
            for field_name, field_value in fields.items():
                parts.append(f"--{boundary}\r\n".encode())
                parts.append(f'Content-Disposition: form-data; name="{field_name}"\r\n\r\n'.encode())
                parts.append(str(field_value).encode())
                parts.append(b"\r\n")
            parts.append(f"--{boundary}\r\n".encode())
            parts.append(f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'.encode())
            parts.append(b"Content-Type: text/markdown\r\n\r\n")
            parts.append(content)
            parts.append(b"\r\n")
            parts.append(f"--{boundary}--\r\n".encode())
            body = b"".join(parts)
            request = urllib.request.Request(
                url, data=body, method="POST",
                headers={"Content-Type": f"multipart/form-data; boundary={boundary}",
                         "User-Agent": self.user_agent,
                         "Content-Length": str(len(body))})
            with urllib.request.urlopen(request, timeout=self.timeout):
                pass
        key = ticket.get("key") or ticket.get("document_key")
        state = "submitted"
        if key:
            deadline = time.time() + poll_seconds
            while time.time() < deadline:
                status = self.knowledgebase_document_status(key, conversation_id, datapack_id)
                state = status.get("state", state)
                if state in {"completed", "failed", "abandoned", "oversized"}:
                    return {"already_uploaded": False, "document_key": key, "state": state,
                            "status": status, "ticket": ticket}
                time.sleep(4)
        return {"already_uploaded": False, "document_key": key, "state": state, "ticket": ticket}

    def knowledgebase_document_status(self, document_key: str, conversation_id: str,
                                      datapack_id: Optional[str] = None) -> Dict[str, Any]:
        args: Dict[str, Any] = {"document_key": document_key, "conversation_id": conversation_id}
        if datapack_id:
            args["datapack_id"] = datapack_id
        return self.call("knowledgebase_document_status", args)

    # -- artifacts ---------------------------------------------------------- #
    def artifact_put(self, filename: str, content: bytes, content_type: str,
                     conversation_id: str, datapack_id: Optional[str] = None,
                     agent_id: Optional[str] = None) -> Dict[str, Any]:
        args: Dict[str, Any] = {"filename": filename,
                                "content_base64": base64.b64encode(content).decode(),
                                "content_type": content_type,
                                "conversation_id": conversation_id}
        if datapack_id:
            args["datapack_id"] = datapack_id
        if agent_id:
            args["agent_id"] = agent_id
        return self.call("artifact_put", args)


# --------------------------------------------------------------------------- #
# offline backend
# --------------------------------------------------------------------------- #
class MockMeko:
    """Deterministic offline stand-in with the same shapes as ``MekoMCP``.

    Scoring is lexical overlap (Jaccard over tokens with a phrase bonus). It is
    good enough to exercise the demo end to end and to keep the tests hermetic;
    it is explicitly not a semantic search engine.
    """

    live = False

    def __init__(self, path: str = ".mock_meko_store.json") -> None:
        self.path = path
        self.store: Dict[str, Any] = {"memories": {}, "conversations": {},
                                      "messages": [], "documents": {}, "artifacts": {},
                                      "token_usage": []}
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as handle:
                self.store = json.load(handle)
        self.call_log: List[str] = []

    def _save(self) -> None:
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump(self.store, handle, indent=1, sort_keys=True)

    def _log(self, name: str) -> None:
        self.call_log.append(name)

    # -- datapacks ---------------------------------------------------------- #
    def datapack_list(self, query: str = "") -> Dict[str, Any]:
        self._log("datapack_list")
        rows = [{"datapack_id": self.datapack_id, "datapack_name": "mock-datapack",
                 "grant": "owner"}]
        if query:
            rows = [r for r in rows if query.lower() in r["datapack_name"]]
        return {"datapacks": rows}

    datapack_id = "00000000-0000-4000-8000-000000000000"

    def datapack_create(self, name: str, description: str = "") -> Dict[str, Any]:
        self._log("datapack_create")
        return {"datapack_id": self.datapack_id, "name": name}

    def ensure_datapack(self, name: str, description: str = "") -> str:
        return self.datapack_id

    # -- conversations ------------------------------------------------------ #
    def conversation_create(self, agent_id: str, session_id: str, title: str = "",
                           metadata: Optional[Dict[str, Any]] = None,
                           datapack_id: Optional[str] = None) -> Dict[str, Any]:
        self._log("conversation_create")
        conv_id = hashlib.md5(session_id.encode()).hexdigest()
        self.store["conversations"][conv_id] = {"agent_id": agent_id, "session_id": session_id,
                                                "title": title, "metadata": metadata or {}}
        self._save()
        return {"id": conv_id, "agent_id": agent_id, "title": title}

    def conversation_add_message(self, conversation_id: str, input_: str, output: str,
                                 agent_id: Optional[str] = None, reasoning: Optional[str] = None,
                                 plan: Optional[List[str]] = None,
                                 metadata: Optional[Dict[str, Any]] = None,
                                 seed: Optional[str] = None,
                                 datapack_id: Optional[str] = None) -> Dict[str, Any]:
        self._log("conversation_add_message")
        message_id = hashlib.md5((seed or f"{conversation_id}:{input_}").encode()).hexdigest()
        if not any(m["id"] == message_id for m in self.store["messages"]):
            self.store["messages"].append({
                "id": message_id, "conversation_id": conversation_id, "input": input_,
                "output": output, "agent_id": agent_id, "reasoning": reasoning,
                "plan": plan or [], "metadata": metadata or {}})
            self._save()
        return {"id": message_id, "message_id": message_id}

    def track_token_usage(self, conversation_id: str, name: str, input_tokens: int,
                          output_tokens: int, model: Optional[str] = None,
                          message_id: Optional[str] = None,
                          datapack_id: Optional[str] = None) -> Dict[str, Any]:
        self._log("track_token_usage")
        self.store["token_usage"].append({"conversation_id": conversation_id, "name": name,
                                          "input_tokens": input_tokens,
                                          "output_tokens": output_tokens,
                                          "total_tokens": input_tokens + output_tokens,
                                          "model": model, "message_id": message_id})
        self._save()
        return {"recorded": True}

    # -- memory ------------------------------------------------------------- #
    def memory_add(self, text: str, conversation_id: str, agent_id: Optional[str] = None,
                   metadata: Optional[Dict[str, Any]] = None,
                   datapack_id: Optional[str] = None) -> Dict[str, Any]:
        self._log("memory_add")
        mem_id = hashlib.md5(text.encode()).hexdigest()
        event = "ADD" if mem_id not in self.store["memories"] else "UPDATE"
        self.store["memories"][mem_id] = {"id": mem_id, "memory": text,
                                          "agent_id": agent_id, "metadata": metadata or {},
                                          "run_id": conversation_id}
        self._save()
        return {"results": [{"id": mem_id, "memory": text, "event": event}]}

    def memory_get_all(self, conversation_id: str, datapack_id: Optional[str] = None,
                       agent_id: Optional[str] = None, page: int = 1,
                       page_size: int = 100) -> Dict[str, Any]:
        self._log("memory_get_all")
        rows = list(self.store["memories"].values())
        return {"results": rows, "total_pages": 1, "page": page, "page_size": page_size}

    def list_memory_texts(self, conversation_id: str, datapack_id: Optional[str] = None) -> List[str]:
        return [row["memory"] for row in self.store["memories"].values()]

    # -- search ------------------------------------------------------------- #
    def _score(self, query: str, text: str) -> float:
        q, t = set(_tokens(query)), set(_tokens(text))
        if not q or not t:
            return 0.0
        overlap = len(q & t) / len(q | t)
        phrase = 0.15 if query.lower().split()[0] in text.lower() else 0.0
        return round(min(0.99, overlap * 2.2 + phrase), 4)

    def context_search(self, query: str, conversation_id: str,
                       datapack_id: Optional[str] = None, agent_id: Optional[str] = None,
                       limit: int = 5, force_source: str = "auto") -> Dict[str, Any]:
        self._log("context_search")
        memory = [dict(row, score=self._score(query, row["memory"]))
                  for row in self.store["memories"].values()]
        memory = sorted(memory, key=lambda r: r["score"], reverse=True)[:limit]
        knowledge = []
        for doc in self.store["documents"].values():
            for chunk in doc["chunks"]:
                knowledge.append({"id": doc["document_id"], "content": chunk,
                                  "filename": doc["filename"],
                                  "score": self._score(query, chunk)})
        knowledge = sorted(knowledge, key=lambda r: r["score"], reverse=True)[:limit]
        hits = [{"id": m["id"], "input": m["input"], "output": m["output"],
                 "score": self._score(query, m["input"] + " " + m["output"])}
                for m in self.store["messages"]]
        hits = sorted(hits, key=lambda r: r["score"], reverse=True)[:limit]
        best = max([r["score"] for r in memory + knowledge + hits] or [0.0])
        band = "high" if best >= 0.5 else "mid" if best >= 0.2 else "low"
        hint = {"high": "Strong match.", "mid": "Partial match: use these results, and tell the user what is missing.",
                "low": "Weak match: say what is missing and ingest it."}[band]
        sent = sum(estimate_tokens(r.get("memory") or r.get("content") or r.get("output") or "")
                   for r in memory + knowledge + hits)
        return {"results": {"knowledge_base": knowledge, "memory": memory,
                            "conversation": {"hits": hits, "thread": []}},
                "token_savings": {"total_tokens": max(sent * 10, 1000),
                                  "tokens_saved": max(sent * 10, 1000) - sent},
                "match_quality": band, "agent_hint": hint}

    def knowledgebase_search(self, query: str, conversation_id: str, datapack_id: str,
                             agent_id: Optional[str] = None, limit: int = 5) -> Dict[str, Any]:
        self._log("knowledgebase_search")
        return {"results": self.context_search(query, conversation_id)["results"]["knowledge_base"]}

    # -- knowledge base upload ---------------------------------------------- #
    def knowledgebase_upload_document(self, filename: str, content: bytes,
                                      conversation_id: str, datapack_id: Optional[str] = None,
                                      agent_id: Optional[str] = None,
                                      poll_seconds: int = 0) -> Dict[str, Any]:
        self._log("knowledgebase_upload_document")
        digest = hashlib.sha256(content).hexdigest()
        if digest in self.store["documents"]:
            return {"already_uploaded": True, "document_key": digest}
        text = content.decode("utf-8")
        chunks = [c.strip() for c in re.split(r"\n\s*\n", text) if c.strip()]
        self.store["documents"][digest] = {"document_id": digest, "filename": filename,
                                           "chunks": chunks, "size": len(content)}
        self._save()
        return {"already_uploaded": False, "document_key": digest, "state": "completed"}

    def knowledgebase_document_status(self, document_key: str, conversation_id: str,
                                      datapack_id: Optional[str] = None) -> Dict[str, Any]:
        self._log("knowledgebase_document_status")
        doc = self.store["documents"].get(document_key)
        return {"state": "completed" if doc else "failed"}

    # -- artifacts ---------------------------------------------------------- #
    def artifact_put(self, filename: str, content: bytes, content_type: str,
                     conversation_id: str, datapack_id: Optional[str] = None,
                     agent_id: Optional[str] = None) -> Dict[str, Any]:
        self._log("artifact_put")
        digest = hashlib.sha256(content).hexdigest()
        self.store["artifacts"][digest] = {"filename": filename, "content_type": content_type,
                                           "content_base64": base64.b64encode(content).decode()}
        self._save()
        return {"content_hash": digest, "filename": filename}


def normalise_hits(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Flatten a ``context_search`` response into ``[{source, id, text, score}]``.

    Handles both the live Meko Cloud field names (``memory``, ``chunk_text``,
    ``content``, ``rerank_score``) and the mock backend's simplified shapes.
    Identical texts are deduplicated, keeping the highest score.
    """
    results = payload.get("results", {}) if isinstance(payload, dict) else {}
    hits: List[Dict[str, Any]] = []
    for bucket, rows in (("memory", results.get("memory") or []),
                         ("knowledge_base", results.get("knowledge_base") or [])):
        for row in rows:
            if not isinstance(row, dict):
                continue
            text = (row.get("memory") or row.get("chunk_text") or row.get("content")
                    or row.get("text") or row.get("chunk") or "")
            score = (row.get("score") if row.get("score") is not None
                     else row.get("rerank_score") if row.get("rerank_score") is not None
                     else row.get("rank") or 0.0)
            hits.append({"source": bucket, "id": row.get("id") or row.get("document_id"),
                         "text": text, "score": float(score or 0.0)})
    conversation = results.get("conversation") or {}
    for row in conversation.get("hits") or []:
        if isinstance(row, dict):
            text = (row.get("content")
                    or f"{row.get('input', '')} {row.get('output', '')}".strip())
            hits.append({"source": "conversation", "id": row.get("id"), "text": text,
                         "score": float(row.get("score") or 0.0)})
    hits = [h for h in hits if h["text"]]
    deduped: Dict[str, Dict[str, Any]] = {}
    for hit in hits:
        key = hit["source"] + ":" + " ".join(hit["text"].split())[:240]
        if key not in deduped or hit["score"] > deduped[key]["score"]:
            deduped[key] = hit
    return sorted(deduped.values(), key=lambda h: h["score"], reverse=True)


def make_backend(kind: str, mock_path: str = ".mock_meko_store.json") -> Any:
    if kind == "mock":
        return MockMeko(mock_path)
    if kind == "meko":
        return MekoMCP()
    raise MekoError(f"unknown backend: {kind}")
