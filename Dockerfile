FROM ros:jazzy-ros-base-noble AS builder

SHELL ["/bin/bash", "-o", "pipefail", "-c"]
ENV ROS_DISTRO=jazzy \
    DEBIAN_FRONTEND=noninteractive

ARG BASALT_ROS2_REPO=https://github.com/roboticsmick/basalt_ros2.git
ARG BASALT_ROS2_REF=7f28bd67e1c66250885d15c16555db38d76b0987

RUN apt-get update && apt-get install -y --no-install-recommends \
      build-essential cmake git ca-certificates pkg-config libbz2-dev nlohmann-json3-dev \
      libboost-all-dev libeigen3-dev libfmt-dev libgl1-mesa-dev libglew-dev libopencv-dev libtbb-dev libyaml-cpp-dev \
      python3-colcon-common-extensions \
      ros-jazzy-ament-cmake ros-jazzy-rclcpp ros-jazzy-rclcpp-components \
      ros-jazzy-rosbag2-cpp ros-jazzy-rosbag2-storage ros-jazzy-rosbag2-storage-default-plugins \
      ros-jazzy-cv-bridge ros-jazzy-image-transport ros-jazzy-message-filters \
      ros-jazzy-nav-msgs ros-jazzy-sensor-msgs ros-jazzy-geometry-msgs ros-jazzy-std-msgs \
      ros-jazzy-tf2 ros-jazzy-tf2-ros ros-jazzy-tf2-eigen \
      ros-jazzy-image-proc ros-jazzy-stereo-image-proc ros-jazzy-depth-image-proc \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/basalt_ws/src
RUN git clone "${BASALT_ROS2_REPO}" basalt_ros2 \
    && cd basalt_ros2 \
    && git checkout "${BASALT_ROS2_REF}" \
    && perl -0pi -e 's/(message.*Found Eigen headers.*\n)/$1if(NOT TARGET Eigen3::Eigen)\n  add_library(Eigen3::Eigen INTERFACE IMPORTED)\n  set_target_properties(Eigen3::Eigen PROPERTIES\n    INTERFACE_INCLUDE_DIRECTORIES "\${EIGEN3_INCLUDE_DIR}")\nendif()\n/' CMakeLists.txt \
    && grep -n "Eigen3::Eigen" CMakeLists.txt

WORKDIR /opt/basalt_ws
RUN bash -lc 'source /opt/ros/${ROS_DISTRO}/setup.bash && \
    colcon build --merge-install --parallel-workers 1 \
      --packages-select basalt_ros2 \
      --cmake-args \
        -DCMAKE_BUILD_TYPE=Release \
        -DCXX_MARCH=x86-64 \
        -DEIGEN3_INCLUDE_DIR=/usr/include/eigen3 \
        -DBASALT_BUILTIN_EIGEN=OFF \
        -DBASALT_BUILD_CALIBRATION_TOOLS=OFF'

FROM ros:jazzy-ros-base-noble

SHELL ["/bin/bash", "-o", "pipefail", "-c"]
LABEL org.opencontainers.image.source="https://github.com/bjoernellens1/splatograph-basalt-vio" \
      org.opencontainers.image.description="ROS2 Jazzy Basalt VIO container for Splatograph pose input" \
      org.opencontainers.image.licenses="BSD-3-Clause"

ENV ROS_DISTRO=jazzy \
    DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
      libboost-all-dev libeigen3-dev libfmt-dev libgl1-mesa-dev libglew-dev libopencv-dev libtbb-dev libyaml-cpp-dev \
      ros-jazzy-rclcpp ros-jazzy-rclcpp-components \
      ros-jazzy-rosbag2-cpp ros-jazzy-rosbag2-storage ros-jazzy-rosbag2-storage-default-plugins \
      ros-jazzy-cv-bridge ros-jazzy-image-transport ros-jazzy-message-filters \
      ros-jazzy-nav-msgs ros-jazzy-sensor-msgs ros-jazzy-geometry-msgs ros-jazzy-std-msgs \
      ros-jazzy-tf2 ros-jazzy-tf2-ros ros-jazzy-tf2-eigen \
      ros-jazzy-image-proc ros-jazzy-stereo-image-proc ros-jazzy-depth-image-proc \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /opt/basalt_ws /opt/basalt_ws
COPY scripts/slam-launch /usr/local/bin/slam-launch
COPY scripts/smoke.sh /usr/local/bin/splatograph-smoke
RUN chmod +x /usr/local/bin/slam-launch /usr/local/bin/splatograph-smoke

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["slam-launch"]
