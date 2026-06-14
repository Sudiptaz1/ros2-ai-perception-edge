"""JSON helpers for passing detections through std_msgs/String."""

from __future__ import annotations

import json
from typing import Any, Dict, Iterable, List, Optional

from .detectors import Detection


def detections_to_json(
    detections: Iterable[Detection],
    stamp_sec: float,
    frame_id: str,
    source_latency_ms: Optional[float] = None,
) -> str:
    payload: Dict[str, Any] = {
        "stamp_sec": stamp_sec,
        "frame_id": frame_id,
        "source_latency_ms": source_latency_ms,
        "count": 0,
        "detections": [],
    }
    det_list: List[Dict[str, Any]] = [det.to_dict() for det in detections]
    payload["count"] = len(det_list)
    payload["detections"] = det_list
    return json.dumps(payload, separators=(",", ":"))


def parse_detections_json(message: str) -> Dict[str, Any]:
    try:
        payload = json.loads(message)
    except json.JSONDecodeError:
        return {"stamp_sec": 0.0, "count": 0, "detections": []}

    if not isinstance(payload, dict):
        return {"stamp_sec": 0.0, "count": 0, "detections": []}

    detections = payload.get("detections", [])
    if not isinstance(detections, list):
        detections = []

    payload["detections"] = detections
    payload["count"] = int(payload.get("count", len(detections)) or 0)
    payload["stamp_sec"] = float(payload.get("stamp_sec", 0.0) or 0.0)
    return payload
