#!/usr/bin/env python3
"""Publish a slow forward command to /cmd_vel_raw for safety-gating tests."""

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node


class TestCmdPublisher(Node):
    def __init__(self):
        super().__init__('test_cmd_vel_publisher')
        self.pub = self.create_publisher(Twist, '/cmd_vel_raw', 10)
        self.timer = self.create_timer(0.2, self.on_timer)

    def on_timer(self):
        msg = Twist()
        msg.linear.x = 0.2
        self.pub.publish(msg)


def main():
    rclpy.init()
    node = TestCmdPublisher()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
