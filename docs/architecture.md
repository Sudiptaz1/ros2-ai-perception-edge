# Architecture

## Purpose

This project demonstrates an edge robotics perception subsystem suitable for an autonomous or semi-autonomous machine-control stack.

The goal is not to claim production autonomy. The goal is to show the same practical software pattern used in robotics systems:

1. Acquire sensor data.
2. Convert sensor data into perception outputs.
3. Publish perception outputs through middleware.
4. Use perception outputs to enforce a safety behavior.
5. Deploy the stack as a repeatable Embedded Linux service.

## Nodes

### `camera_publisher_node`

Reads frames from a USB camera or video file using OpenCV and publishes ROS2 images.

Publishes:

- `/camera/image_raw` — `sensor_msgs/Image`

### `perception_node`

Subscribes to images, runs detection, and publishes machine-readable detections plus an annotated image.

Subscribes:

- `/camera/image_raw` — `sensor_msgs/Image`

Publishes:

- `/perception/detections` — `std_msgs/String` JSON
- `/perception/annotated_image` — `sensor_msgs/Image`

### `safety_supervisor_node`

Converts perception results into a stop decision. It also gates velocity commands.

Subscribes:

- `/perception/detections` — `std_msgs/String`
- `/cmd_vel_raw` — `geometry_msgs/Twist`

Publishes:

- `/safety/obstacle_stop` — `std_msgs/Bool`
- `/cmd_vel_safe` — `geometry_msgs/Twist`

### `performance_monitor_node`

Reports perception rate, latency, and average detection count.

Subscribes:

- `/perception/detections` — `std_msgs/String`

## Why JSON instead of custom ROS2 messages?

For a portfolio project, JSON through `std_msgs/String` keeps the package simple and easier to build on a fresh machine. A production project would usually define a custom message or use `vision_msgs`.

## Safety behavior

The safety supervisor commands a stop if:

- a detected obstacle has an estimated distance below `min_obstacle_distance_m`, or
- a detected obstacle has a bounding box area above `min_stop_area_px`, or
- detection messages become stale for longer than `max_detection_age_sec`.

This creates a simple fail-safe behavior: no fresh perception means no motion.

## Embedded Linux deployment

The project includes a systemd service because embedded robotics systems often need to start automatically after boot, log to the system journal, and recover after crashes.

The Dockerfile is included for repeatable builds and demos.
