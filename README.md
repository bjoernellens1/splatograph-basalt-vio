# Splatograph Basalt VIO ROS2 Jazzy Container

CPU/AMD-compatible ROS2 Jazzy Basalt visual-inertial odometry image for Splatograph pose input.

This image packages the `basalt_ros2` wrapper, which vendors the Basalt VIO implementation and exposes a ROS2 node for stereo image plus IMU input.

## Image

```bash
docker pull ghcr.io/bjoernellens1/splatograph-basalt-vio:jazzy
```

## Run

```bash
docker compose up slam
```

For bag replay from `./bags`:

```bash
BAG_PATH=/bags/input docker compose --profile bag up bag slam
```

For Splatograph integration:

```bash
docker compose -f compose.splatograph.yml up
```

## ROS Contract

Default input/output topics are documented in `config/default.yaml`.

Inputs:

- `/oak/left/image_raw`
- `/oak/right/image_raw`
- `/oak/imu/data`

Outputs:

- `/slam/odom`
- `/slam/status`
- `/slam/keypoint_ratio`
- `/tf` when `PUBLISH_TRANSFORM=true`

Basalt VIO needs calibrated stereo image and IMU streams. RGB-D-only TUM Freiburg bags are useful as startup/interface checks only; they do not provide the stereo plus IMU sensor contract needed for a meaningful Basalt VIO trajectory.

## Configuration

Override topics and frames with environment variables:

```bash
LEFT_IMAGE_TOPIC=/camera/left/image_raw \
RIGHT_IMAGE_TOPIC=/camera/right/image_raw \
IMU_TOPIC=/imu \
ODOM_FRAME=odom \
BASE_FRAME=base_link \
docker compose up slam
```

Override Basalt files with:

```bash
BASALT_CALIB_PATH=/config/calibration.yaml \
BASALT_CONFIG_PATH=/config/vio_config.yaml \
docker compose up slam
```

## Upstream

- Basalt VIO: https://gitlab.com/VladyslavUsenko/basalt
- ROS2 wrapper: https://github.com/roboticsmick/basalt_ros2
- Pinned wrapper reference for initial implementation: `main@7f28bd67e1c66250885d15c16555db38d76b0987`
- ROS distro: Jazzy
- Platform: `linux/amd64`
- Runtime policy: CPU/AMD-compatible, no NVIDIA runtime dependency

## Ecosystem

This is part of the **Splatograph** streaming 3DGS stack. See
[bjoernellens1/splatograph/docs/ECOSYSTEM_CONTRIBUTIONS.md](https://github.com/bjoernellens1/splatograph/blob/main/docs/ECOSYSTEM_CONTRIBUTIONS.md)
for the full dependency graph, per-repo contributions, and AMD/ROCm
(gfx1151) + NVIDIA/CUDA port notes.

## Smoke Test

```bash
docker build -t ghcr.io/bjoernellens1/splatograph-basalt-vio:jazzy .
docker run --rm ghcr.io/bjoernellens1/splatograph-basalt-vio:jazzy splatograph-smoke
docker compose config
```
