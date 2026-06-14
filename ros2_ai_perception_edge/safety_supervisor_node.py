"""Safety supervisor: detections + raw velocity -> safe velocity command."""

from __future__ import annotations

import time
from typing import Any, Dict, List

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from std_msgs.msg import Bool, String

from .messages import parse_detections_json


class SafetySupervisorNode(Node):
    """Blocks robot motion when perception reports a close or large obstacle."""

    def __init__(self) -> None:
        super().__init__('safety_supervisor_node')

        self.declare_parameter('min_obstacle_distance_m', 1.2)
        self.declare_parameter('min_stop_area_px', 12000)
        self.declare_parameter('max_detection_age_sec', 0.75)
        self.declare_parameter('pass_through_when_clear', True)
        self.declare_parameter('raw_cmd_topic', '/cmd_vel_raw')
        self.declare_parameter('safe_cmd_topic', '/cmd_vel_safe')

        self.min_distance_m = float(self.get_parameter('min_obstacle_distance_m').value)
        self.min_stop_area_px = int(self.get_parameter('min_stop_area_px').value)
        self.max_detection_age_sec = float(self.get_parameter('max_detection_age_sec').value)
        self.pass_through_when_clear = bool(self.get_parameter('pass_through_when_clear').value)

        raw_cmd_topic = str(self.get_parameter('raw_cmd_topic').value)
        safe_cmd_topic = str(self.get_parameter('safe_cmd_topic').value)

        self.stop_pub = self.create_publisher(Bool, '/safety/obstacle_stop', 10)
        self.safe_cmd_pub = self.create_publisher(Twist, safe_cmd_topic, 10)

        self.detection_sub = self.create_subscription(
            String, '/perception/detections', self._on_detections, 10
        )
        self.cmd_sub = self.create_subscription(Twist, raw_cmd_topic, self._on_raw_cmd, 10)

        self.last_detection_wall_time = 0.0
        self.last_payload: Dict[str, Any] = {"count": 0, "detections": []}
        self.obstacle_stop = False
        self.timer = self.create_timer(0.10, self._publish_stop_state)

        self.get_logger().info(
            f'Safety supervisor started: stop if distance <= {self.min_distance_m} m or area >= {self.min_stop_area_px} px'
        )

    def _on_detections(self, msg: String) -> None:
        self.last_detection_wall_time = time.time()
        self.last_payload = parse_detections_json(msg.data)
        self.obstacle_stop = self._should_stop(self.last_payload.get('detections', []))

    def _on_raw_cmd(self, msg: Twist) -> None:
        safe_msg = Twist()
        if not self.obstacle_stop and self.pass_through_when_clear:
            safe_msg = msg
        self.safe_cmd_pub.publish(safe_msg)

    def _publish_stop_state(self) -> None:
        stale = (time.time() - self.last_detection_wall_time) > self.max_detection_age_sec
        if stale:
            # Conservative behavior: if perception disappears, stop the robot.
            self.obstacle_stop = True

        stop_msg = Bool()
        stop_msg.data = bool(self.obstacle_stop)
        self.stop_pub.publish(stop_msg)

        if self.obstacle_stop:
            self.safe_cmd_pub.publish(Twist())

    def _should_stop(self, detections: List[Dict[str, Any]]) -> bool:
        for det in detections:
            distance_m = det.get('distance_m')
            area_px = int(det.get('area_px', 0) or 0)
            score = float(det.get('score', 0.0) or 0.0)

            if score <= 0.0:
                continue
            if distance_m is not None and float(distance_m) <= self.min_distance_m:
                return True
            if area_px >= self.min_stop_area_px:
                return True
        return False


def main(args=None) -> None:
    rclpy.init(args=args)
    node = SafetySupervisorNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
