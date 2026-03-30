"""
Galaxea R1 Pro 相机封装。
参考: https://docs.galaxea-dynamics.com/zh/Guide/R1Pro/software_introduction/ros2/R1Pro_Software_Introduction_ROS2/

- 仅订阅图像/深度 topic，无控制接口。
- 支持底盘多目、腕部、头部等相机 (CompressedImage / Image)。
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import CompressedImage, Image


# ---------- 话题名常量 (与官方文档一致) ----------
TOPIC_CAMERA_CHASSIS_FRONT_LEFT = '/hdas/camera_chassis_front_left/rgb/compressed'
TOPIC_CAMERA_CHASSIS_FRONT_RIGHT = '/hdas/camera_chassis_front_right/rgb/compressed'
TOPIC_CAMERA_CHASSIS_LEFT = '/hdas/camera_chassis_left/rgb/compressed'
TOPIC_CAMERA_CHASSIS_RIGHT = '/hdas/camera_chassis_right/rgb/compressed'
TOPIC_CAMERA_CHASSIS_REAR = '/hdas/camera_chassis_rear/rgb/compressed'
TOPIC_CAMERA_WRIST_LEFT = '/hdas/camera_wrist_left/color/image_raw/compressed'
TOPIC_CAMERA_WRIST_RIGHT = '/hdas/camera_wrist_right/color/image_raw/compressed'
TOPIC_CAMERA_HEAD = '/hdas/camera_head/left_raw/image_raw_color/compressed'  # 头部左目
TOPIC_CAMERA_HEAD_RIGHT = '/hdas/camera_head/right_raw/image_raw_color/compressed'  # 头部右目
TOPIC_DEPTH_WRIST_LEFT = '/hdas/camera_wrist_left/aligned_depth_to_color/image_raw'
TOPIC_DEPTH_WRIST_RIGHT = '/hdas/camera_wrist_right/aligned_depth_to_color/image_raw'
TOPIC_DEPTH_HEAD = '/hdas/camera_head/depth/depth_registered'  # 头部左目深度
TOPIC_DEPTH_HEAD_RIGHT = '/hdas/camera_head/right_raw/depth_registered'  # 头部右目深度


class Camera:
    """
    R1 Pro 多路相机：订阅 RGB 压缩图与深度图，仅提供读取接口。
    各 get_* 返回最新一帧消息，未收到时为 None。
    """

    def __init__(self, node: Node):
        self._node = node
        self._images = {}
        self._depths = {}

        _compressed_topics = [
            (TOPIC_CAMERA_CHASSIS_FRONT_LEFT, 'chassis_front_left'),
            (TOPIC_CAMERA_CHASSIS_FRONT_RIGHT, 'chassis_front_right'),
            (TOPIC_CAMERA_CHASSIS_LEFT, 'chassis_left'),
            (TOPIC_CAMERA_CHASSIS_RIGHT, 'chassis_right'),
            (TOPIC_CAMERA_CHASSIS_REAR, 'chassis_rear'),
            (TOPIC_CAMERA_WRIST_LEFT, 'wrist_left'),
            (TOPIC_CAMERA_WRIST_RIGHT, 'wrist_right'),
            (TOPIC_CAMERA_HEAD, 'head'),
            (TOPIC_CAMERA_HEAD_RIGHT, 'head_right'),
        ]
        for topic, key in _compressed_topics:
            node.create_subscription(
                CompressedImage, topic,
                lambda msg, k=key: self._cb_compressed(k, msg), 10
            )
            self._images[key] = None

        _depth_topics = [
            (TOPIC_DEPTH_WRIST_LEFT, 'wrist_left'),
            (TOPIC_DEPTH_WRIST_RIGHT, 'wrist_right'),
            (TOPIC_DEPTH_HEAD, 'head'),
            (TOPIC_DEPTH_HEAD_RIGHT, 'head_right'),
        ]
        for topic, key in _depth_topics:
            node.create_subscription(
                Image, topic,
                lambda msg, k=key: self._cb_depth(k, msg), 10
            )
            self._depths[key] = None

    def _cb_compressed(self, key: str, msg: CompressedImage) -> None:
        self._images[key] = msg

    def _cb_depth(self, key: str, msg: Image) -> None:
        self._depths[key] = msg

    # ---------- RGB (CompressedImage) ----------

    def get_image_chassis_front_left(self) -> CompressedImage | None:
        """底盘左前相机 RGB 压缩图。"""
        return self._images.get('chassis_front_left')

    def get_image_chassis_front_right(self) -> CompressedImage | None:
        """底盘右前相机 RGB 压缩图。"""
        return self._images.get('chassis_front_right')

    def get_image_chassis_left(self) -> CompressedImage | None:
        """底盘左侧相机 RGB 压缩图。"""
        return self._images.get('chassis_left')

    def get_image_chassis_right(self) -> CompressedImage | None:
        """底盘右侧相机 RGB 压缩图。"""
        return self._images.get('chassis_right')

    def get_image_chassis_rear(self) -> CompressedImage | None:
        """底盘后方相机 RGB 压缩图。"""
        return self._images.get('chassis_rear')

    def get_image_wrist_left(self) -> CompressedImage | None:
        """左腕相机 RGB 压缩图 (如存在)。"""
        return self._images.get('wrist_left')

    def get_image_wrist_right(self) -> CompressedImage | None:
        """右腕相机 RGB 压缩图 (如存在)。"""
        return self._images.get('wrist_right')

    def get_image_head(self) -> CompressedImage | None:
        """头部左目相机 RGB 压缩图 (如存在)。"""
        return self._images.get('head')

    def get_image_head_right(self) -> CompressedImage | None:
        """头部右目相机 RGB 压缩图 (如存在)。"""
        return self._images.get('head_right')

    # ---------- 深度 (Image, 16UC1 / 32FC1) ----------

    def get_depth_wrist_left(self) -> Image | None:
        """左腕相机深度图 (如存在)，encoding 通常 16UC1。"""
        return self._depths.get('wrist_left')

    def get_depth_wrist_right(self) -> Image | None:
        """右腕相机深度图。"""
        return self._depths.get('wrist_right')

    def get_depth_head(self) -> Image | None:
        """头部左目相机深度图 (如存在)，encoding 通常 32FC1。"""
        return self._depths.get('head')

    def get_depth_head_right(self) -> Image | None:
        """头部右目相机深度图 (如存在)。"""
        return self._depths.get('head_right')
