"""ROS2 perception node: Image in -> detections + annotated image out."""

from __future__ import annotations

import time
from typing import List

import cv2
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String

from .detectors import ColorObstacleDetector, Detection, OnnxYoloDetector
from .messages import detections_to_json


class PerceptionNode(Node):
    def __init__(self) -> None:
        super().__init__('perception_node')

        self.declare_parameter('detector_type', 'color')
        self.declare_parameter('onnx_model_path', '')
        self.declare_parameter('confidence_threshold', 0.35)
        self.declare_parameter('hsv_lower', [5, 90, 90])
        self.declare_parameter('hsv_upper', [40, 255, 255])
        self.declare_parameter('min_area_px', 600)
        self.declare_parameter('known_object_height_m', 0.30)
        self.declare_parameter('focal_length_px', 700.0)
        self.declare_parameter('publish_annotated_image', True)
        self.declare_parameter('input_topic', '/camera/image_raw')

        detector_type = str(self.get_parameter('detector_type').value).lower()
        confidence_threshold = float(self.get_parameter('confidence_threshold').value)

        if detector_type == 'onnx':
            model_path = str(self.get_parameter('onnx_model_path').value)
            if not model_path:
                raise RuntimeError('detector_type=onnx requires onnx_model_path')
            self.detector = OnnxYoloDetector(
                model_path=model_path,
                confidence_threshold=confidence_threshold,
            )
        elif detector_type == 'color':
            self.detector = ColorObstacleDetector(
                hsv_lower=self.get_parameter('hsv_lower').value,
                hsv_upper=self.get_parameter('hsv_upper').value,
                min_area_px=int(self.get_parameter('min_area_px').value),
                known_object_height_m=float(self.get_parameter('known_object_height_m').value),
                focal_length_px=float(self.get_parameter('focal_length_px').value),
            )
        else:
            raise RuntimeError(f'Unsupported detector_type: {detector_type}')

        self.bridge = CvBridge()
        self.publish_annotated_image = bool(self.get_parameter('publish_annotated_image').value)
        input_topic = str(self.get_parameter('input_topic').value)

        self.detection_pub = self.create_publisher(String, '/perception/detections', 10)
        self.annotated_pub = self.create_publisher(Image, '/perception/annotated_image', 10)
        self.subscription = self.create_subscription(Image, input_topic, self._on_image, 10)

        self.frame_count = 0
        self.last_log_time = time.time()
        self.get_logger().info(f'Perception node started with detector_type={detector_type}')

    def _on_image(self, msg: Image) -> None:
        start = time.time()
        try:
            frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        except Exception as exc:  # pylint: disable=broad-except
            self.get_logger().error(f'Failed to convert image: {exc}')
            return

        detections: List[Detection] = self.detector.detect(frame)
        now_ros = self.get_clock().now()
        now_sec = float(now_ros.nanoseconds) / 1e9
        latency_ms = (time.time() - start) * 1000.0

        detection_msg = String()
        detection_msg.data = detections_to_json(
            detections=detections,
            stamp_sec=now_sec,
            frame_id=msg.header.frame_id,
            source_latency_ms=round(latency_ms, 3),
        )
        self.detection_pub.publish(detection_msg)

        if self.publish_annotated_image:
            annotated = self.detector.annotate(frame, detections)
            image_msg = self.bridge.cv2_to_imgmsg(annotated, encoding='bgr8')
            image_msg.header.stamp = now_ros.to_msg()
            image_msg.header.frame_id = msg.header.frame_id
            self.annotated_pub.publish(image_msg)

        self._log_rate(latency_ms, len(detections))

    def _log_rate(self, latency_ms: float, count: int) -> None:
        self.frame_count += 1
        now = time.time()
        elapsed = now - self.last_log_time
        if elapsed >= 5.0:
            fps = self.frame_count / elapsed
            self.get_logger().info(
                f'Perception FPS={fps:.1f}, last_latency_ms={latency_ms:.1f}, detections={count}'
            )
            self.frame_count = 0
            self.last_log_time = now


def main(args=None) -> None:
    rclpy.init(args=args)
    node = PerceptionNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
