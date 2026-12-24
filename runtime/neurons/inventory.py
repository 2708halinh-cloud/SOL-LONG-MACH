"""Load a source-bound inventory into a graph of file, namespace and tool neurons."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any

from .system import GateState, NeuromorphicGraph


def load_neuromorphic_inventory(manifest_path: str | Path) -> NeuromorphicGraph:
    """Load only observed metadata; do not invoke tools or infer authorization."""
    manifest_path = Path(manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema") != "SOL_NEUROMORPHIC_CARRIER_INVENTORY_MANIFEST_V1":
        raise ValueError("INVENTORY_MANIFEST_SCHEMA_MISMATCH")
    graph = NeuromorphicGraph()
    namespaces = {}
    for item in manifest.get("namespaces", []):
        node = graph.add_carrier(
            kind=item["kind"], name=item["name"], source_ref=item["source_ref"],
            provenance={"snapshot_id": manifest.get("snapshot_id"), "observed_at": manifest.get("observed_at")},
            effect="NAMESPACE_CARRIER", state=GateState.OPEN,
        )
        namespaces[item["name"]] = node.neuron_id
    tool_count = 0
    seen_tool_names = set()
    for chunk_ref in manifest.get("tool_chunks", []):
        chunk_path = manifest_path.parent / chunk_ref["path"].split("/")[-1]
        chunk_bytes = chunk_path.read_bytes()
        expected_sha = chunk_ref.get("sha")
        if expected_sha:
            import hashlib
            blob_sha = hashlib.sha1(b"blob " + str(len(chunk_bytes)).encode() + bytes([0]) + chunk_bytes).hexdigest()
            if blob_sha != expected_sha:
                raise ValueError("TOOL_CHUNK_HASH_MISMATCH:" + chunk_path.name)
        chunk = json.loads(chunk_bytes.decode("utf-8"))
        if chunk.get("schema") != "SOL_PLATFORM_TOOL_NEURON_CHUNK_V1":
            raise ValueError("TOOL_CHUNK_SCHEMA_MISMATCH")
        tools = chunk.get("tools", [])
        if len(tools) != chunk_ref.get("item_count") or len(tools) != chunk.get("item_count"):
            raise ValueError("TOOL_CHUNK_COUNT_MISMATCH")
        for item in tools:
            name = item["name"]
            if name in seen_tool_names:
                raise ValueError("DUPLICATE_TOOL_NEURON:" + name)
            seen_tool_names.add(name)
            node = graph.add_carrier(
                kind="TOOL", name=name, source_ref=item["source_ref"],
                provenance={
                    "snapshot_id": manifest.get("snapshot_id"),
                    "namespace": item["namespace"],
                    "description_excerpt": item.get("description_excerpt", ""),
                    "authorization": item.get("authorization", "NOT_INFERRED"),
                    "execution_state": item.get("execution_state", "DESCRIPTOR_ONLY_NOT_EXECUTED"),
                },
                effect=item.get("effect_classification", "UNVERIFIED"),
                state=GateState.OPEN,
            )
            namespace_id = namespaces.get(item["namespace"])
            if not namespace_id:
                raise ValueError("TOOL_NAMESPACE_MISSING:" + name)
            graph.add_relation(namespace_id, node.neuron_id)
            tool_count += 1
    for item in manifest.get("file_neurons", []):
        graph.add_carrier(
            kind="FILE", name=item["name"], source_ref=item["source_ref"],
            provenance={
                "snapshot_id": manifest.get("snapshot_id"),
                "content_hash": item.get("content_hash"),
                "content_hash_type": item.get("content_hash_type"),
                "status": item.get("status"),
            },
            effect=item.get("kind", "SOURCE_CARRIER"),
            state=GateState.OPEN,
        )
    if tool_count != manifest.get("tool_neuron_count"):
        raise ValueError("TOOL_NEURON_TOTAL_MISMATCH")
    if len(graph.neurons) != manifest.get("expected_graph_nodes"):
        raise ValueError("GRAPH_NODE_TOTAL_MISMATCH")
    return graph
