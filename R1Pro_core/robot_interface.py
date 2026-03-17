"""
Galaxea R1 Pro 统一门面：聚合 arm、torso、chassis、gripper、camera、lidar、imu、bms、remote_controller。
使用前需先创建 rclpy 节点并传入；或使用 create_robot() 在单节点下创建各组件。
"""
from __future__ import annotations

import rclpy
from rclpy.node import Node

from .arm import Arm
from .torso import Torso
from .chassis import Chassis
from .gripper import Gripper
from .camera import Camera
from .lidar import Lidar
from .imu import Imu
from .bms import Bms
from .remote_controller import RemoteController


def create_robot(node_name: str = 'r1pro_robot') -> tuple[Node, 'RobotInterface']:
    """
    创建 ROS 2 节点与 R1 Pro 门面，便于单脚本使用。
<<<<<<< HEAD
    若尚未初始化 ROS2，会先调用 rclpy.init()；若已由调用方初始化则不再重复 init。
=======
>>>>>>> 4ca785bc63e737e7ff565c25b2b806ff1edc8d97

    Args:
        node_name: 节点名称。

    Returns:
        (node, robot): 需在外部 spin node，例如:
          node, robot = create_robot()
          robot.arm.get_arm_left_feedback()
          rclpy.spin(node)
    """
<<<<<<< HEAD
    if not rclpy.ok():
        rclpy.init()
=======
    rclpy.init()
>>>>>>> 4ca785bc63e737e7ff565c25b2b806ff1edc8d97
    node = Node(node_name)
    robot = RobotInterface(node)
    return node, robot


class RobotInterface:
    """R1 Pro 统一接口：包含 arm、torso、chassis、gripper、camera、lidar、imu、bms、remote_controller。"""

    def __init__(self, node: Node):
        """
        初始化各子模块（均使用同一 node）。

        Args:
            node: rclpy 节点实例。
        """
        self._node = node
        self.arm = Arm(node)
        self.torso = Torso(node)
        self.chassis = Chassis(node)
        self.gripper = Gripper(node)
        self.camera = Camera(node)
        self.lidar = Lidar(node)
        self.imu = Imu(node)
        self.bms = Bms(node)
        self.remote_controller = RemoteController(node)

    @property
    def node(self) -> Node:
        """返回内部节点，用于 spin 或创建 timer 等。"""
        return self._node
