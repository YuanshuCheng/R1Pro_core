"""
Galaxea R1 Pro 激光雷达封装。
参考: https://docs.galaxea-dynamics.com/zh/Guide/R1Pro/software_introduction/ros2/R1Pro_Software_Introduction_ROS2/

- 仅订阅点云 topic，无控制接口。
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import PointCloud2


TOPIC_LIDAR_CHASSIS_LEFT = '/hdas/lidar_chassis_left'


class Lidar:
    """R1 Pro 底盘左侧雷达：订阅点云，仅提供读取接口。"""

    def __init__(self, node: Node):
        self._node = node
        self._pointcloud = None
        node.create_subscription(
            PointCloud2, TOPIC_LIDAR_CHASSIS_LEFT, self._cb, 10
        )

    def _cb(self, msg: PointCloud2) -> None:
        self._pointcloud = msg

    def get_pointcloud(self) -> PointCloud2 | None:
        """
        返回最新一帧点云 (sensor_msgs/PointCloud2)。

        Returns:
            最新 PointCloud2 消息，未收到时为 None。
        """
        return self._pointcloud
