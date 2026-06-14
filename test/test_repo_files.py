from pathlib import Path


def test_required_files_exist():
    root = Path(__file__).resolve().parents[1]
    required = [
        'README.md',
        'package.xml',
        'setup.py',
        'launch/perception_edge.launch.py',
        'config/params.yaml',
        'deployment/ros2-ai-perception-edge.service',
        'docker/Dockerfile.humble',
    ]
    missing = [path for path in required if not (root / path).exists()]
    assert not missing
