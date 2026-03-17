"""
Galaxea R1 Pro IMU 封装。
参考: https://docs.galaxea-dynamics.com/zh/Guide/R1Pro/software_introduction/ros2/R1Pro_Software_Introduction_ROS2/

- 仅订阅 IMU topic，无控制接口。
"""

import rclpy
from rclpy.node import Node
<<<<<<< HEAD
from sensor_msgs.msg import Imu as ImuMsg
=======
from sensor_msgs.msg import Imu
>>>>>>> 4ca785bc63e737e7ff565c25b2b806ff1edc8d97


TOPIC_IMU_CHASSIS = '/hdas/imu_chassis'
TOPIC_IMU_TORSO = '/hdas/imu_torso'


class Imu:
    """R1 Pro 底盘与躯干 IMU：订阅 orientation、angular_velocity、linear_acceleration。"""

    def __init__(self, node: Node):
        self._node = node
        self._imu_chassis = None
        self._imu_torso = None
<<<<<<< HEAD
        node.create_subscription(ImuMsg, TOPIC_IMU_CHASSIS, self._cb_chassis, 10)
        node.create_subscription(ImuMsg, TOPIC_IMU_TORSO, self._cb_torso, 10)

    def _cb_chassis(self, msg: ImuMsg) -> None:
        self._imu_chassis = msg

    def _cb_torso(self, msg: ImuMsg) -> None:
        self._imu_torso = msg

    def get_imu_chassis(self) -> ImuMsg | None:
=======
        node.create_subscription(Imu, TOPIC_IMU_CHASSIS, self._cb_chassis, 10)
        node.create_subscription(Imu, TOPIC_IMU_TORSO, self._cb_torso, 10)

    def _cb_chassis(self, msg: Imu) -> None:
        self._imu_chassis = msg

    def _cb_torso(self, msg: Imu) -> None:
        self._imu_torso = msg

    def get_imu_chassis(self) -> Imu | None:
>>>>>>> 4ca785bc63e737e7ff565c25b2b806ff1edc8d97
        """
        返回底盘 IMU 数据 (orientation 四元数、angular_velocity、linear_acceleration)。

        Returns:
            sensor_msgs/Imu，未收到时为 None。
        """
        return self._imu_chassis

<<<<<<< HEAD
    def get_imu_torso(self) -> ImuMsg | None:
=======
    def get_imu_torso(self) -> Imu | None:
>>>>>>> 4ca785bc63e737e7ff565c25b2b806ff1edc8d97
        """返回躯干 IMU 数据。"""
        return self._imu_torso
