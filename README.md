# ROS2 AI Perception Edge

A GitHub-ready showcase project for an **AI perception node with Embedded Linux deployment**.

This package demonstrates a robotics perception pipeline that can run on Ubuntu 22.04 / ROS2 Humble, Raspberry Pi, or NVIDIA Jetson-class Embedded Linux devices.

## What this project shows

- ROS2 Python nodes for camera capture, perception, safety supervision, and performance monitoring
- Real-time camera input using OpenCV + `cv_bridge`
- Obstacle detection pipeline with two modes:
  - `color`: self-contained cone/obstacle detector using OpenCV HSV thresholding
  - `onnx`: optional ONNX Runtime detector path for YOLO-style models
- ROS2 topic pipeline:
  - `/camera/image_raw`
  - `/perception/detections`
  - `/perception/annotated_image`
  - `/safety/obstacle_stop`
  - `/cmd_vel_raw` -> `/cmd_vel_safe`
- Embedded Linux deployment assets:
  - systemd service
  - Dockerfile
  - setup scripts
  - runtime parameters
- Basic unit tests and GitHub Actions workflow

## System architecture

```text
USB Camera / Video File
        |
        v
camera_publisher_node.py
        |  sensor_msgs/Image
        v
perception_node.py  ----->  /perception/annotated_image
        |  std_msgs/String JSON detections
        v
safety_supervisor_node.py  <----- /cmd_vel_raw
        |
        v
/cmd_vel_safe + /safety/obstacle_stop

performance_monitor_node.py listens to detections and reports FPS/latency.
```

## Tested target platform

Recommended target:

- Ubuntu 22.04
- ROS2 Humble
- Python 3.10
- USB camera or video file

This repository is designed to be reasonable for:

- Laptop Ubuntu development
- Raspberry Pi 4/5 running Ubuntu 22.04
- NVIDIA Jetson running Ubuntu-based JetPack with ROS2 installed

## Quick start on Ubuntu 22.04 + ROS2 Humble

### 1. Install ROS2 Humble

Follow the official ROS2 Humble Ubuntu install guide first.

### 2. Create a ROS2 workspace

```bash
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws/src
git clone <your-github-repo-url> ros2-ai-perception-edge
cd ~/ros2_ws
```

### 3. Install dependencies

```bash
sudo apt update
sudo apt install -y \
  python3-colcon-common-extensions \
  python3-opencv \
  ros-humble-cv-bridge \
  ros-humble-sensor-msgs \
  ros-humble-geometry-msgs \
  ros-humble-std-msgs
```

Optional ONNX mode:

```bash
python3 -m pip install --user onnxruntime
```

### 4. Build

```bash
cd ~/ros2_ws
source /opt/ros/humble/setup.bash
colcon build --packages-select ros2_ai_perception_edge
source install/setup.bash
```

### 5. Run with a USB camera

```bash
ros2 launch ros2_ai_perception_edge perception_edge.launch.py image_source:=0 detector_type:=color
```

### 6. Run with a video file

```bash
ros2 launch ros2_ai_perception_edge perception_edge.launch.py image_source:=/path/to/video.mp4 detector_type:=color
```

### 7. View topics

```bash
ros2 topic list
ros2 topic echo /perception/detections
ros2 topic echo /safety/obstacle_stop
```

To view images, run RViz2 or use `rqt_image_view` if installed:

```bash
sudo apt install -y ros-humble-rqt-image-view
rqt_image_view
```

## Parameters

Edit `config/params.yaml` or override from launch.

Important parameters:

| Parameter | Purpose |
|---|---|
| `image_source` | Camera index like `0`, or video path |
| `camera_frame_id` | Frame ID for ROS image header |
| `detector_type` | `color` or `onnx` |
| `onnx_model_path` | Path to optional `.onnx` model |
| `confidence_threshold` | Minimum detection score |
| `min_obstacle_distance_m` | Stop threshold when distance estimate is available |
| `max_detection_age_sec` | Safety timeout for stale detections |

## ONNX / YOLO mode

Place an ONNX model under `models/`, for example:

```text
models/yolov8n.onnx
```

Then launch:

```bash
ros2 launch ros2_ai_perception_edge perception_edge.launch.py \
  image_source:=0 \
  detector_type:=onnx \
  onnx_model_path:=$(pwd)/src/ros2-ai-perception-edge/models/yolov8n.onnx
```

The included ONNX parser supports common YOLO-like outputs, but model output formats vary. If your model has a custom output shape, modify `OnnxYoloDetector._parse_outputs()` in `ros2_ai_perception_edge/detectors.py`.

## Embedded Linux deployment using systemd

After building the workspace on the target device:

```bash
sudo cp deployment/ros2-ai-perception-edge.service /etc/systemd/system/
sudo nano /etc/systemd/system/ros2-ai-perception-edge.service
```

Update these lines to match your Linux username and workspace path:

```ini
User=ubuntu
WorkingDirectory=/home/ubuntu/ros2_ws
ExecStart=/bin/bash -lc 'source /opt/ros/humble/setup.bash && source /home/ubuntu/ros2_ws/install/setup.bash && ros2 launch ros2_ai_perception_edge perception_edge.launch.py image_source:=0 detector_type:=color'
```

Enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable ros2-ai-perception-edge.service
sudo systemctl start ros2-ai-perception-edge.service
sudo systemctl status ros2-ai-perception-edge.service
```

View logs:

```bash
journalctl -u ros2-ai-perception-edge.service -f
```

## Docker deployment

```bash
docker build -f docker/Dockerfile.humble -t ros2-ai-perception-edge:humble .
```

Run with host camera access:

```bash
docker run --rm -it --net=host --privileged \
  -v /dev:/dev \
  ros2-ai-perception-edge:humble
```

## Testing

The unit tests avoid ROS runtime dependency and validate the detector logic.

```bash
python3 -m pip install --user -r requirements-dev.txt
pytest -q
```

Inside a ROS2 workspace, run:

```bash
colcon test --packages-select ros2_ai_perception_edge
colcon test-result --verbose
```

## Suggested demo video checklist

Record a short screen video showing:

1. Launching the ROS2 stack
2. Camera topic publishing
3. Detection JSON output
4. Annotated image output
5. Obstacle stop topic switching from `false` to `true`
6. systemd or Docker deployment command

## Resume bullet

> Built and deployed a ROS2 AI perception pipeline on Embedded Linux, integrating camera input, obstacle detection, runtime safety supervision, annotated image publishing, latency/FPS monitoring, Docker packaging, and systemd-based startup for edge robotics operation.

## GitHub commit commands

```bash
git init
git add .
git commit -m "Add ROS2 AI perception edge deployment project"
git branch -M main
git remote add origin <your-github-repo-url>
git push -u origin main
```
