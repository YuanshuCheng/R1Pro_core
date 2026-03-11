"""
Galaxea R1 Pro 遥控器信号封装。
参考: https://docs.galaxea-dynamics.com/zh/Guide/R1Pro/software_introduction/ros2/R1Pro_Software_Introduction_ROS2/

- 仅订阅 /controller topic，无控制接口。
- 模式: 2 遥控器控制底盘, 5 上位机控制底盘。
"""

import rclpy
from rclpy.node import Node

try:
    from hdas_msg.msg import ControllerSignalStamped
except ImportError:
    ControllerSignalStamped = None


TOPIC_CONTROLLER = '/controller'


class RemoteController:
    """R1 Pro 遥控器：订阅摇杆与模式。"""

    def __init__(self, node: Node):
        self._node = node
        self._msg = None
        if ControllerSignalStamped is not None:
            node.create_subscription(
                ControllerSignalStamped, TOPIC_CONTROLLER, self._cb, 10
            )
        else:
            self._node.get_logger().warn(
                'hdas_msg.ControllerSignalStamped 未安装，遥控器订阅未创建。'
            )

    def _cb(self, msg) -> None:
        self._msg = msg

    def get_signal(self):
        """
        返回最新遥控器消息 (hdas_msg/ControllerSignalStamped)。

        Returns:
            含 data.left_x_axis, data.left_y_axis, data.right_x_axis, data.right_y_axis, mode。
            未安装 hdas_msg 或未收到时为 None。
        """
        return self._msg

    def get_left_x_axis(self) -> float | None:
        """左摇杆 x。"""
        return self._get_axis('left_x_axis')

    def get_left_y_axis(self) -> float | None:
        """左摇杆 y。"""
        return self._get_axis('left_y_axis')

    def get_right_x_axis(self) -> float | None:
        """右摇杆 x。"""
        return self._get_axis('right_x_axis')

    def get_right_y_axis(self) -> float | None:
        """右摇杆 y。"""
        return self._get_axis('right_y_axis')

    def _get_axis(self, name: str):
        if self._msg is None:
            return None
        data = getattr(self._msg, 'data', None)
        if data is None:
            return None
        return getattr(data, name, None)

    def get_mode(self) -> int | None:
        """
        控制模式: 2 遥控器控制底盘, 5 上位机控制底盘。

        Returns:
            mode 字段值，无数据时返回 None。
        """
        if self._msg is not None and hasattr(self._msg, 'mode'):
            return getattr(self._msg, 'mode', None)
        return None
