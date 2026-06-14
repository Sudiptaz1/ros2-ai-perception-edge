# GitHub Project Summary

## Project title

ROS2 AI Perception Edge: Embedded Linux Camera Perception and Safety Supervisor

## Short description

A ROS2-based perception pipeline for edge robotics that integrates camera input, object/obstacle detection, safety-stop logic, performance monitoring, Docker packaging, and systemd deployment for Embedded Linux.

## Good resume bullet

Built and deployed a ROS2 AI perception pipeline on Embedded Linux, integrating camera input, obstacle detection, runtime safety supervision, annotated image publishing, latency/FPS monitoring, Docker packaging, and systemd-based startup for edge robotics operation.

## Interview talking points

- I separated the system into ROS2 nodes so the camera, perception, safety, and monitoring responsibilities are modular.
- I used ROS topics to create a data pipeline from raw camera frames to machine-readable detections and safety decisions.
- I added a fail-safe behavior: if perception data becomes stale, the safety node commands stop.
- I included systemd deployment to show how this would run automatically on an Embedded Linux target.
- I included Docker packaging for reproducible testing and deployment.
