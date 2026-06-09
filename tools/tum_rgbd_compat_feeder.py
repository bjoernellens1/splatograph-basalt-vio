#!/usr/bin/env python3
"""Publish a full TUM RGB-D Freiburg scene as a Basalt ROS2 compatibility feed.

This is intentionally not a valid Basalt VIO benchmark: TUM Freiburg RGB-D has
one RGB camera and accelerometer samples, while Basalt VIO expects calibrated
stereo plus IMU gyro/accel. The feed is useful to stress the ROS2 image/IMU
interface over a full TUM scene.
"""

import json
import math
import threading
import time
from pathlib import Path

import cv2
import rclpy
from rclpy.executors import SingleThreadedExecutor
from builtin_interfaces.msg import Time
from nav_msgs.msg import Odometry
from rclpy.node import Node
from sensor_msgs.msg import Image, Imu

DATA = Path("/data/tum")
OUT = Path("/output")
LEFT_TOPIC = "/tum/left/image_raw"
RIGHT_TOPIC = "/tum/right/image_raw"
IMU_TOPIC = "/tum/imu/data"
ODOM_TOPIC = "/slam/odom"


def parse_assoc(path: Path):
    rows = []
    for line in path.read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        timestamp, relpath = line.split()[:2]
        rows.append((float(timestamp), relpath))
    return rows


def parse_imu(path: Path):
    rows = []
    for line in path.read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        timestamp, ax, ay, az = line.split()[:4]
        rows.append((float(timestamp), float(ax), float(ay), float(az)))
    return rows


def stamp(sec_float: float):
    sec = int(math.floor(sec_float))
    nsec = int(round((sec_float - sec) * 1_000_000_000))
    if nsec >= 1_000_000_000:
        sec += 1
        nsec -= 1_000_000_000
    msg = Time()
    msg.sec = sec
    msg.nanosec = nsec
    return msg


def image_msg(img, timestamp: float, frame_id: str):
    msg = Image()
    msg.header.stamp = stamp(timestamp)
    msg.header.frame_id = frame_id
    msg.height, msg.width = img.shape[:2]
    msg.encoding = "bgr8"
    msg.is_bigendian = 0
    msg.step = msg.width * 3
    msg.data = img.tobytes()
    return msg


def imu_msg(timestamp: float, ax: float, ay: float, az: float):
    msg = Imu()
    msg.header.stamp = stamp(timestamp)
    msg.header.frame_id = "imu"
    msg.linear_acceleration.x = ax
    msg.linear_acceleration.y = ay
    msg.linear_acceleration.z = az
    msg.orientation_covariance[0] = -1.0
    msg.angular_velocity_covariance[0] = -1.0
    return msg


class TumFeeder(Node):
    def __init__(self):
        super().__init__("tum_full_feeder")
        self.left = self.create_publisher(Image, LEFT_TOPIC, 20)
        self.right = self.create_publisher(Image, RIGHT_TOPIC, 20)
        self.imu = self.create_publisher(Imu, IMU_TOPIC, 200)
        self.odom_count = 0
        self.last_odom_stamp = None
        self.create_subscription(Odometry, ODOM_TOPIC, self.on_odom, 50)

    def on_odom(self, msg):
        self.odom_count += 1
        self.last_odom_stamp = msg.header.stamp.sec + msg.header.stamp.nanosec / 1e9


def main():
    rclpy.init()
    node = TumFeeder()
    executor = SingleThreadedExecutor()
    executor.add_node(node)
    spin_thread = threading.Thread(target=executor.spin)
    spin_thread.start()

    rgb = parse_assoc(DATA / "rgb.txt")
    imu = parse_imu(DATA / "accelerometer.txt")
    start_wall = time.time()
    imu_i = 0
    published_imu = 0
    published_rgb = 0
    errors = []

    time.sleep(2.0)
    for idx, (timestamp, relpath) in enumerate(rgb):
        while imu_i < len(imu) and imu[imu_i][0] <= timestamp:
            node.imu.publish(imu_msg(*imu[imu_i]))
            imu_i += 1
            published_imu += 1

        img = cv2.imread(str(DATA / relpath), cv2.IMREAD_COLOR)
        if img is None:
            errors.append(f"missing image {relpath}")
            continue

        node.left.publish(image_msg(img, timestamp, "tum_left_optical_frame"))
        node.right.publish(image_msg(img, timestamp, "tum_right_optical_frame"))
        published_rgb += 1

        if idx + 1 < len(rgb):
            dt = max(0.0, rgb[idx + 1][0] - timestamp)
            time.sleep(min(dt, 0.05))

    while imu_i < len(imu):
        node.imu.publish(imu_msg(*imu[imu_i]))
        imu_i += 1
        published_imu += 1

    time.sleep(8.0)
    summary = {
        "dataset": str(DATA),
        "mode": "tum_rgbd_compatibility_stress_left_equals_right",
        "valid_vio_benchmark": False,
        "reason": "TUM Freiburg RGB-D has one RGB camera and accelerometer, not calibrated stereo plus full IMU gyroscope.",
        "published_rgb_frames_each_camera": published_rgb,
        "published_imu_accel_samples": published_imu,
        "odom_count": node.odom_count,
        "last_odom_stamp": node.last_odom_stamp,
        "errors": errors[:20],
        "elapsed_wall_seconds": round(time.time() - start_wall, 3),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    executor.shutdown()
    node.destroy_node()
    rclpy.shutdown()
    spin_thread.join(timeout=2.0)


if __name__ == "__main__":
    main()
