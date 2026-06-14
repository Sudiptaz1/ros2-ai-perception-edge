#!/usr/bin/env bash
set -euo pipefail

# Helper script for Ubuntu 22.04 machines after ROS2 Humble repositories are enabled.
# For the base ROS2 installation, follow the official ROS2 Humble Ubuntu guide.

sudo apt update
sudo apt install -y \
  python3-colcon-common-extensions \
  python3-opencv \
  python3-pip \
  ros-humble-cv-bridge \
  ros-humble-geometry-msgs \
  ros-humble-rqt-image-view \
  ros-humble-sensor-msgs \
  ros-humble-std-msgs \
  v4l-utils

python3 -m pip install --user --upgrade pip
python3 -m pip install --user pytest PyYAML

echo "Dependencies installed. Now build with:"
echo "  cd ~/ros2_ws && source /opt/ros/humble/setup.bash && colcon build --packages-select ros2_ai_perception_edge"
