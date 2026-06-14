# Test Plan

## Unit tests

Run:

```bash
pytest -q
```

Covered:

- color detector detects a synthetic orange rectangle
- color detector ignores small noise
- detection JSON serialization/deserialization

## Manual ROS2 tests

### Test 1: Node launch

Command:

```bash
ros2 launch ros2_ai_perception_edge perception_edge.launch.py image_source:=0 detector_type:=color
```

Expected result:

- all four nodes start
- `/camera/image_raw` publishes
- `/perception/detections` publishes JSON
- `/safety/obstacle_stop` publishes boolean state

### Test 2: Obstacle stop

1. Put an orange/yellow object in front of the camera.
2. Run:

```bash
ros2 topic echo /safety/obstacle_stop
```

Expected result:

- obstacle present: `data: true`
- obstacle removed: `data: false`

### Test 3: Command gating

Publish raw velocity:

```bash
ros2 topic pub /cmd_vel_raw geometry_msgs/msg/Twist "{linear: {x: 0.2}, angular: {z: 0.0}}"
```

Expected result:

- if obstacle is clear, `/cmd_vel_safe` passes the command
- if obstacle is present, `/cmd_vel_safe` becomes zero

### Test 4: Perception failure safety

Stop the camera node or block the camera stream.

Expected result:

- after `max_detection_age_sec`, `/safety/obstacle_stop` becomes `true`

## Demo acceptance criteria

A successful demo video should show:

- ROS2 launch command
- camera feed
- annotated detection image
- detection JSON output
- obstacle stop behavior
- performance logs
