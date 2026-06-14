"""Launch the complete ROS2 AI perception edge stack."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    image_source = LaunchConfiguration('image_source')
    detector_type = LaunchConfiguration('detector_type')
    onnx_model_path = LaunchConfiguration('onnx_model_path')
    publish_fps = LaunchConfiguration('publish_fps')

    return LaunchDescription(
        [
            DeclareLaunchArgument('image_source', default_value='0'),
            DeclareLaunchArgument('detector_type', default_value='color'),
            DeclareLaunchArgument('onnx_model_path', default_value=''),
            DeclareLaunchArgument('publish_fps', default_value='15.0'),
            Node(
                package='ros2_ai_perception_edge',
                executable='camera_publisher',
                name='camera_publisher_node',
                output='screen',
                parameters=[
                    {
                        'image_source': image_source,
                        'publish_fps': publish_fps,
                        'camera_frame_id': 'camera_link',
                        'image_width': 640,
                        'image_height': 480,
                    }
                ],
            ),
            Node(
                package='ros2_ai_perception_edge',
                executable='perception',
                name='perception_node',
                output='screen',
                parameters=[
                    {
                        'detector_type': detector_type,
                        'onnx_model_path': onnx_model_path,
                        'confidence_threshold': 0.35,
                        'hsv_lower': [5, 90, 90],
                        'hsv_upper': [40, 255, 255],
                        'min_area_px': 600,
                        'known_object_height_m': 0.30,
                        'focal_length_px': 700.0,
                        'publish_annotated_image': True,
                        'input_topic': '/camera/image_raw',
                    }
                ],
            ),
            Node(
                package='ros2_ai_perception_edge',
                executable='safety_supervisor',
                name='safety_supervisor_node',
                output='screen',
                parameters=[
                    {
                        'min_obstacle_distance_m': 1.2,
                        'min_stop_area_px': 12000,
                        'max_detection_age_sec': 0.75,
                        'pass_through_when_clear': True,
                        'raw_cmd_topic': '/cmd_vel_raw',
                        'safe_cmd_topic': '/cmd_vel_safe',
                    }
                ],
            ),
            Node(
                package='ros2_ai_perception_edge',
                executable='performance_monitor',
                name='performance_monitor_node',
                output='screen',
                parameters=[{'report_period_sec': 5.0}],
            ),
        ]
    )
