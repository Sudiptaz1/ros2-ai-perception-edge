from glob import glob
from setuptools import find_packages, setup

package_name = 'ros2_ai_perception_edge'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
        ('share/' + package_name + '/docs', glob('docs/*.md')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Sudipta',
    maintainer_email='your.email@example.com',
    description='ROS2 AI perception pipeline with Embedded Linux deployment assets.',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'camera_publisher = ros2_ai_perception_edge.camera_publisher_node:main',
            'perception = ros2_ai_perception_edge.perception_node:main',
            'safety_supervisor = ros2_ai_perception_edge.safety_supervisor_node:main',
            'performance_monitor = ros2_ai_perception_edge.performance_monitor_node:main',
        ],
    },
)
