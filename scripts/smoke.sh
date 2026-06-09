#!/usr/bin/env bash
set -eo pipefail

source /opt/ros/${ROS_DISTRO:-jazzy}/setup.bash
source /opt/basalt_ws/install/setup.bash

ros2 pkg prefix basalt_ros2 >/dev/null
test -x /opt/basalt_ws/install/lib/basalt_ros2/visual_odometry_node
test -f "$(ros2 pkg prefix basalt_ros2)/share/basalt_ros2/config/basalt_ros2/vio_config.yaml"
command -v slam-launch >/dev/null
