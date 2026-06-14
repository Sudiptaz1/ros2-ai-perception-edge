import json

import cv2
import numpy as np

from ros2_ai_perception_edge.detectors import ColorObstacleDetector, Detection
from ros2_ai_perception_edge.messages import detections_to_json, parse_detections_json


def test_color_detector_detects_orange_rectangle():
    image = np.zeros((240, 320, 3), dtype=np.uint8)
    # BGR orange rectangle. HSV falls within default detector range.
    cv2.rectangle(image, (100, 60), (210, 190), (0, 140, 255), -1)

    detector = ColorObstacleDetector(min_area_px=300)
    detections = detector.detect(image)

    assert len(detections) == 1
    det = detections[0]
    assert det.label == 'obstacle'
    assert det.score > 0.4
    assert det.area_px > 10000
    assert det.distance_m is not None


def test_color_detector_ignores_small_noise():
    image = np.zeros((240, 320, 3), dtype=np.uint8)
    cv2.rectangle(image, (10, 10), (15, 15), (0, 140, 255), -1)

    detector = ColorObstacleDetector(min_area_px=300)
    detections = detector.detect(image)

    assert detections == []


def test_detections_json_roundtrip():
    det = Detection(
        label='obstacle',
        score=0.91,
        bbox_xyxy=(1, 2, 3, 4),
        center_xy=(2, 3),
        area_px=20,
        distance_m=1.25,
    )

    text = detections_to_json([det], stamp_sec=123.4, frame_id='camera_link', source_latency_ms=5.2)
    payload = parse_detections_json(text)

    assert payload['stamp_sec'] == 123.4
    assert payload['frame_id'] == 'camera_link'
    assert payload['count'] == 1
    assert payload['detections'][0]['label'] == 'obstacle'
    assert payload['detections'][0]['bbox_xyxy'] == [1, 2, 3, 4]


def test_invalid_json_is_safe():
    payload = parse_detections_json('not-json')
    assert payload['count'] == 0
    assert payload['detections'] == []
