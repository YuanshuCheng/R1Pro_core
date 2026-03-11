"""
Galaxea R1 Pro BMS 封装。
参考: https://docs.galaxea-dynamics.com/zh/Guide/R1Pro/software_introduction/ros2/R1Pro_Software_Introduction_ROS2/

- 仅订阅 BMS topic，无控制接口。
"""

import rclpy
from rclpy.node import Node

try:
    from hdas_msg.msg import Bms as BmsMsg
except ImportError:
    BmsMsg = None


TOPIC_BMS = '/hdas/bms'


class Bms:
    """R1 Pro 电池 BMS：订阅电压、电流、剩余电量。"""

    def __init__(self, node: Node):
        self._node = node
        self._bms_msg = None
        if BmsMsg is not None:
            node.create_subscription(BmsMsg, TOPIC_BMS, self._cb, 10)
        else:
            self._node.get_logger().warn(
                'hdas_msg.Bms 未安装，BMS 订阅未创建。请从 Galaxea SDK 安装 hdas_msg。'
            )

    def _cb(self, msg) -> None:
        self._bms_msg = msg

    def get_bms(self):
        """
        返回最新 BMS 消息 (hdas_msg/Bms: voltage, current, capital)。

        Returns:
            未安装 hdas_msg 或未收到时为 None。
        """
        return self._bms_msg

    def get_voltage(self) -> float | None:
        """电压 (V)，无数据时返回 None。"""
        if self._bms_msg is not None and hasattr(self._bms_msg, 'voltage'):
            return getattr(self._bms_msg, 'voltage', None)
        return None

    def get_current(self) -> float | None:
        """电流 (A)，无数据时返回 None。"""
        if self._bms_msg is not None and hasattr(self._bms_msg, 'current'):
            return getattr(self._bms_msg, 'current', None)
        return None

    def get_capacity(self) -> float | None:
        """剩余电量 (%)，无数据时返回 None。"""
        if self._bms_msg is not None and hasattr(self._bms_msg, 'capital'):
            return getattr(self._bms_msg, 'capital', None)
        return None
