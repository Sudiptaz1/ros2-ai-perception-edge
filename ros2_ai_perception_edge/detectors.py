"""Detector backends used by the ROS2 perception node.

The module is intentionally importable without ROS2 so it can be unit-tested
on any machine. ROS-specific code lives in the node files.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import cv2
import numpy as np


@dataclass
class Detection:
    """Simple serializable detection object."""

    label: str
    score: float
    bbox_xyxy: Tuple[int, int, int, int]
    center_xy: Tuple[int, int]
    area_px: int
    distance_m: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["bbox_xyxy"] = list(self.bbox_xyxy)
        data["center_xy"] = list(self.center_xy)
        return data


class ColorObstacleDetector:
    """Self-contained obstacle detector for bright orange/yellow cones or boxes.

    This is useful for interviews and demos because it runs without downloading
    any neural-network model. It behaves like a perception component: image in,
    detections out, score thresholding, distance estimate, annotation.
    """

    def __init__(
        self,
        hsv_lower: Sequence[int] = (5, 90, 90),
        hsv_upper: Sequence[int] = (40, 255, 255),
        min_area_px: int = 600,
        known_object_height_m: float = 0.30,
        focal_length_px: float = 700.0,
        label: str = "obstacle",
    ) -> None:
        self.hsv_lower = np.array(hsv_lower, dtype=np.uint8)
        self.hsv_upper = np.array(hsv_upper, dtype=np.uint8)
        self.min_area_px = int(min_area_px)
        self.known_object_height_m = float(known_object_height_m)
        self.focal_length_px = float(focal_length_px)
        self.label = label

    def detect(self, bgr_image: np.ndarray) -> List[Detection]:
        if bgr_image is None or bgr_image.size == 0:
            return []

        hsv = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, self.hsv_lower, self.hsv_upper)

        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        detections: List[Detection] = []

        image_area = float(bgr_image.shape[0] * bgr_image.shape[1])
        for contour in contours:
            area = int(cv2.contourArea(contour))
            if area < self.min_area_px:
                continue

            x, y, w, h = cv2.boundingRect(contour)
            x1, y1, x2, y2 = x, y, x + w, y + h
            center = (x + w // 2, y + h // 2)
            score = min(1.0, 0.40 + (area / max(image_area * 0.08, 1.0)))
            distance_m = self._estimate_distance_m(h)

            detections.append(
                Detection(
                    label=self.label,
                    score=round(float(score), 3),
                    bbox_xyxy=(int(x1), int(y1), int(x2), int(y2)),
                    center_xy=(int(center[0]), int(center[1])),
                    area_px=int(area),
                    distance_m=distance_m,
                )
            )

        detections.sort(key=lambda det: det.area_px, reverse=True)
        return detections

    def annotate(self, bgr_image: np.ndarray, detections: Iterable[Detection]) -> np.ndarray:
        annotated = bgr_image.copy()
        for det in detections:
            x1, y1, x2, y2 = det.bbox_xyxy
            cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 255, 0), 2)
            distance_text = "" if det.distance_m is None else f" {det.distance_m:.2f}m"
            text = f"{det.label} {det.score:.2f}{distance_text}"
            cv2.putText(
                annotated,
                text,
                (x1, max(y1 - 8, 18)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (0, 255, 0),
                2,
                cv2.LINE_AA,
            )
        return annotated

    def _estimate_distance_m(self, bbox_height_px: int) -> Optional[float]:
        if bbox_height_px <= 0 or self.known_object_height_m <= 0 or self.focal_length_px <= 0:
            return None
        distance = (self.known_object_height_m * self.focal_length_px) / float(bbox_height_px)
        return round(float(distance), 3)


class OnnxYoloDetector:
    """Optional YOLO-style ONNX detector.

    This detector is intentionally lightweight. It supports common YOLOv5/v8-like
    output tensors, but ONNX output formats vary by export settings. For a real
    production model, validate output decoding with your exact model.
    """

    def __init__(
        self,
        model_path: str,
        class_names: Optional[Sequence[str]] = None,
        input_size: int = 640,
        confidence_threshold: float = 0.35,
        nms_threshold: float = 0.45,
    ) -> None:
        try:
            import onnxruntime as ort
        except ImportError as exc:  # pragma: no cover - optional dependency
            raise RuntimeError("Install optional dependency with: pip install onnxruntime") from exc

        self.model_path = model_path
        self.input_size = int(input_size)
        self.confidence_threshold = float(confidence_threshold)
        self.nms_threshold = float(nms_threshold)
        self.class_names = list(class_names or ["object"])
        self.session = ort.InferenceSession(model_path, providers=["CPUExecutionProvider"])
        self.input_name = self.session.get_inputs()[0].name

    def detect(self, bgr_image: np.ndarray) -> List[Detection]:  # pragma: no cover - requires model
        if bgr_image is None or bgr_image.size == 0:
            return []

        image, scale, pad = self._letterbox(bgr_image, self.input_size)
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        tensor = rgb.astype(np.float32) / 255.0
        tensor = np.transpose(tensor, (2, 0, 1))[None, :, :, :]

        outputs = self.session.run(None, {self.input_name: tensor})
        raw_boxes = self._parse_outputs(outputs)
        detections = self._postprocess(raw_boxes, bgr_image.shape[:2], scale, pad)
        return detections

    def annotate(self, bgr_image: np.ndarray, detections: Iterable[Detection]) -> np.ndarray:
        annotated = bgr_image.copy()
        for det in detections:
            x1, y1, x2, y2 = det.bbox_xyxy
            cv2.rectangle(annotated, (x1, y1), (x2, y2), (255, 0, 0), 2)
            cv2.putText(
                annotated,
                f"{det.label} {det.score:.2f}",
                (x1, max(y1 - 8, 18)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 0, 0),
                2,
                cv2.LINE_AA,
            )
        return annotated

    @staticmethod
    def _letterbox(image: np.ndarray, size: int) -> Tuple[np.ndarray, float, Tuple[int, int]]:
        h, w = image.shape[:2]
        scale = min(size / w, size / h)
        new_w, new_h = int(round(w * scale)), int(round(h * scale))
        resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
        canvas = np.full((size, size, 3), 114, dtype=np.uint8)
        pad_x = (size - new_w) // 2
        pad_y = (size - new_h) // 2
        canvas[pad_y : pad_y + new_h, pad_x : pad_x + new_w] = resized
        return canvas, scale, (pad_x, pad_y)

    def _parse_outputs(self, outputs: List[np.ndarray]) -> np.ndarray:  # pragma: no cover - requires model
        pred = outputs[0]
        pred = np.squeeze(pred)

        # YOLOv8 often exports as [84, 8400]; transpose to [8400, 84]
        if pred.ndim == 2 and pred.shape[0] < pred.shape[1] and pred.shape[0] in (5, 6, 84, 85):
            pred = pred.T

        if pred.ndim != 2:
            raise RuntimeError(f"Unsupported ONNX output shape: {outputs[0].shape}")

        return pred

    def _postprocess(
        self,
        pred: np.ndarray,
        original_hw: Tuple[int, int],
        scale: float,
        pad: Tuple[int, int],
    ) -> List[Detection]:  # pragma: no cover - requires model
        boxes: List[List[int]] = []
        scores: List[float] = []
        class_ids: List[int] = []

        orig_h, orig_w = original_hw
        pad_x, pad_y = pad

        for row in pred:
            if row.shape[0] < 5:
                continue

            # Common formats:
            # YOLOv8: cx cy w h class_scores...
            # YOLOv5: cx cy w h objectness class_scores...
            cx, cy, bw, bh = row[:4]
            if row.shape[0] == 6:
                score = float(row[4])
                cls_id = int(row[5])
            elif row.shape[0] > 6:
                if row.shape[0] == 85:
                    objectness = float(row[4])
                    cls_scores = row[5:]
                    cls_id = int(np.argmax(cls_scores))
                    score = objectness * float(cls_scores[cls_id])
                else:
                    cls_scores = row[4:]
                    cls_id = int(np.argmax(cls_scores))
                    score = float(cls_scores[cls_id])
            else:
                continue

            if score < self.confidence_threshold:
                continue

            x1 = int((cx - bw / 2 - pad_x) / scale)
            y1 = int((cy - bh / 2 - pad_y) / scale)
            x2 = int((cx + bw / 2 - pad_x) / scale)
            y2 = int((cy + bh / 2 - pad_y) / scale)

            x1 = max(0, min(x1, orig_w - 1))
            y1 = max(0, min(y1, orig_h - 1))
            x2 = max(0, min(x2, orig_w - 1))
            y2 = max(0, min(y2, orig_h - 1))
            boxes.append([x1, y1, max(1, x2 - x1), max(1, y2 - y1)])
            scores.append(score)
            class_ids.append(cls_id)

        indices = cv2.dnn.NMSBoxes(boxes, scores, self.confidence_threshold, self.nms_threshold)
        detections: List[Detection] = []
        if len(indices) == 0:
            return detections

        for idx in np.array(indices).flatten():
            x, y, w, h = boxes[int(idx)]
            cls_id = class_ids[int(idx)]
            label = self.class_names[cls_id] if cls_id < len(self.class_names) else f"class_{cls_id}"
            detections.append(
                Detection(
                    label=label,
                    score=round(float(scores[int(idx)]), 3),
                    bbox_xyxy=(x, y, x + w, y + h),
                    center_xy=(x + w // 2, y + h // 2),
                    area_px=int(w * h),
                )
            )
        return detections
