"""ROS2 node that publishes frames from a USB camera or video file."""

from __future__ import annotations

import time
from typing import Union

import cv2
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from sensor_msgs.msg import Image


def _parse_source(value: Union[str, int]) -> Union[int, str]:
    text = str(value)
    if text.isdigit():
        return int(text)
    return text


class CameraPublisherNode(Node):
    def __init__(self) -> None:
        super().__init__('camera_publisher_node')

        self.declare_parameter('image_source', '0')
        self.declare_parameter('camera_frame_id', 'camera_link')
        self.declare_parameter('publish_fps', 15.0)
        self.declare_parameter('image_width', 640)
        self.declare_parameter('image_height', 480)

        self.image_source = _parse_source(self.get_parameter('image_source').value)
        self.frame_id = str(self.get_parameter('camera_frame_id').value)
        self.publish_fps = float(self.get_parameter('publish_fps').value)
        self.image_width = int(self.get_parameter('image_width').value)
        self.image_height = int(self.get_parameter('image_height').value)

        self.bridge = CvBridge()
        self.publisher = self.create_publisher(Image, '/camera/image_raw', 10)
        self.capture = cv2.VideoCapture(self.image_source)

        if isinstance(self.image_source, int):
            self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.image_width)
            self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.image_height)

        if not self.capture.isOpened():
            self.get_logger().error(f'Unable to open image source: {self.image_source}')
        else:
            self.get_logger().info(f'Publishing camera frames from source: {self.image_source}')

        period = 1.0 / max(self.publish_fps, 1.0)
        self.timer = self.create_timer(period, self._on_timer)
        self.last_warn_time = 0.0

    def _on_timer(self) -> None:
        ok, frame = self.capture.read()
        if not ok:
            # If reading from a video file, loop back to the beginning for demos.
            if not isinstance(self.image_source, int):
                self.capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ok, frame = self.capture.read()

            if not ok:
                now = time.time()
                if now - self.last_warn_time > 2.0:
                    self.get_logger().warn('No frame available from camera/video source')
                    self.last_warn_time = now
                return

        msg = self.bridge.cv2_to_imgmsg(frame, encoding='bgr8')
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = self.frame_id
        self.publisher.publish(msg)

    def destroy_node(self) -> bool:
        if hasattr(self, 'capture') and self.capture is not None:
            self.capture.release()
        return super().destroy_node()


def main(args=None) -> None:
    rclpy.init(args=args)
    node = CameraPublisherNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
