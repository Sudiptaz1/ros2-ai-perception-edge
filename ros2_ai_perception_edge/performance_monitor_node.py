"""Performance monitor for perception detection messages."""

from __future__ import annotations

import statistics
import time
from collections import deque
from typing import Deque

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from .messages import parse_detections_json


class PerformanceMonitorNode(Node):
    def __init__(self) -> None:
        super().__init__('performance_monitor_node')

        self.declare_parameter('report_period_sec', 5.0)
        self.report_period_sec = float(self.get_parameter('report_period_sec').value)

        self.sub = self.create_subscription(String, '/perception/detections', self._on_msg, 10)
        self.latencies_ms: Deque[float] = deque(maxlen=300)
        self.counts: Deque[int] = deque(maxlen=300)
        self.msg_count = 0
        self.last_report = time.time()
        self.get_logger().info('Performance monitor started')

    def _on_msg(self, msg: String) -> None:
        payload = parse_detections_json(msg.data)
        latency = payload.get('source_latency_ms')
        if latency is not None:
            self.latencies_ms.append(float(latency))
        self.counts.append(int(payload.get('count', 0)))
        self.msg_count += 1

        now = time.time()
        elapsed = now - self.last_report
        if elapsed >= self.report_period_sec:
            fps = self.msg_count / elapsed
            avg_latency = statistics.mean(self.latencies_ms) if self.latencies_ms else 0.0
            max_latency = max(self.latencies_ms) if self.latencies_ms else 0.0
            avg_count = statistics.mean(self.counts) if self.counts else 0.0
            self.get_logger().info(
                f'Perception rate={fps:.1f} Hz, avg_latency_ms={avg_latency:.1f}, '
                f'max_latency_ms={max_latency:.1f}, avg_detections={avg_count:.2f}'
            )
            self.msg_count = 0
            self.last_report = now


def main(args=None) -> None:
    rclpy.init(args=args)
    node = PerformanceMonitorNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
