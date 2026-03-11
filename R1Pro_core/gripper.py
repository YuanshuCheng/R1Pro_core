"""
Galaxea R1 Pro 夹爪封装。
参考: https://docs.galaxea-dynamics.com/zh/Guide/R1Pro/software_introduction/ros2/R1Pro_Software_Introduction_ROS2/

- 驱动层: 反馈 /hdas/feedback_gripper_*; 控制 /motion_control/control_gripper_* (MotorControl)
- 目标层: target_position_gripper_*（由夹爪控制节点转发到 control_gripper_*）
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState

try:
    from hdas_msg.msg import MotorControl
except ImportError:
    MotorControl = None


TOPIC_FEEDBACK_GRIPPER_LEFT = '/hdas/feedback_gripper_left'
TOPIC_FEEDBACK_GRIPPER_RIGHT = '/hdas/feedback_gripper_right'
TOPIC_CONTROL_GRIPPER_LEFT = '/motion_control/control_gripper_left'
TOPIC_CONTROL_GRIPPER_RIGHT = '/motion_control/control_gripper_right'
TOPIC_TARGET_POSITION_GRIPPER_LEFT = '/motion_target/target_position_gripper_left'
TOPIC_TARGET_POSITION_GRIPPER_RIGHT = '/motion_target/target_position_gripper_right'

GRIPPER_POSITION_MIN = 0.0   # 完全闭合 (mm)
GRIPPER_POSITION_MAX = 100.0  # 完全张开 (mm)


class Gripper:
    """R1 Pro 左右夹爪：反馈；驱动层 control_gripper_*；目标层 target_position_gripper_*。"""

    def __init__(self, node: Node):
        self._node = node
        self._feedback_left = None
        self._feedback_right = None

        self._sub_left = node.create_subscription(
            JointState, TOPIC_FEEDBACK_GRIPPER_LEFT, self._cb_left, 10
        )
        self._sub_right = node.create_subscription(
            JointState, TOPIC_FEEDBACK_GRIPPER_RIGHT, self._cb_right, 10
        )
        if MotorControl is not None:
            self._pub_control_left = node.create_publisher(
                MotorControl, TOPIC_CONTROL_GRIPPER_LEFT, 10
            )
            self._pub_control_right = node.create_publisher(
                MotorControl, TOPIC_CONTROL_GRIPPER_RIGHT, 10
            )
        else:
            self._pub_control_left = self._pub_control_right = None
        self._pub_target_left = node.create_publisher(
            JointState, TOPIC_TARGET_POSITION_GRIPPER_LEFT, 10
        )
        self._pub_target_right = node.create_publisher(
            JointState, TOPIC_TARGET_POSITION_GRIPPER_RIGHT, 10
        )

    def _cb_left(self, msg: JointState) -> None:
        self._feedback_left = msg

    def _cb_right(self, msg: JointState) -> None:
        self._feedback_right = msg

    def get_gripper_left_feedback(self) -> JointState | None:
        """返回左夹爪反馈，position 为行程 0–100 mm。"""
        return self._feedback_left

    def get_gripper_right_feedback(self) -> JointState | None:
        """返回右夹爪反馈。"""
        return self._feedback_right

    # ---------- 驱动层控制: /motion_control/control_gripper_* (MotorControl) ----------

    def control_gripper_left(
        self,
        p_des: float,
        v_des: float,
        kp: float | None = None,
        kd: float | None = None,
        t_ff: float | None = None,
        mode: int | None = None,
    ) -> None:
        """
        发布左夹爪电机控制 (hdas_msg/MotorControl)。

        Args:
            p_des: 夹爪电机目标位置 (0–100 mm)。
            v_des: 夹爪电机速度。
            kp: 夹爪电机 kp，可选。
            kd: 夹爪电机 kd，可选。
            t_ff: 夹爪力矩，可选。
            mode: 模式，可选。
        """
        if self._pub_control_left is None:
            self._node.get_logger().warn('hdas_msg.MotorControl 未安装，无法发布 control_gripper_left')
            return
        p_des = max(GRIPPER_POSITION_MIN, min(GRIPPER_POSITION_MAX, p_des))
        msg = MotorControl()
        msg.header.stamp = self._node.get_clock().now().to_msg()
        msg.header.frame_id = ''
        msg.p_des = [float(p_des)]
        msg.v_des = [float(v_des)]
        if kp is not None:
            msg.kp = kp
        if kd is not None:
            msg.kd = kd
        if t_ff is not None:
            msg.t_ff = [float(t_ff)]
        if mode is not None:
            msg.mode = mode
        self._pub_control_left.publish(msg)

    def control_gripper_right(
        self,
        p_des: float,
        v_des: float,
        kp: float | None = None,
        kd: float | None = None,
        t_ff: float | None = None,
        mode: int | None = None,
    ) -> None:
        """
        发布右夹爪电机控制 (hdas_msg/MotorControl)。

        Args:
            p_des: 夹爪电机目标位置 (0–100 mm)。
            v_des: 夹爪电机速度。
            kp, kd, t_ff, mode: 可选。
        """
        if self._pub_control_right is None:
            self._node.get_logger().warn('hdas_msg.MotorControl 未安装，无法发布 control_gripper_right')
            return
        p_des = max(GRIPPER_POSITION_MIN, min(GRIPPER_POSITION_MAX, p_des))
        msg = MotorControl()
        msg.header.stamp = self._node.get_clock().now().to_msg()
        msg.header.frame_id = ''
        msg.p_des = [float(p_des)]
        msg.v_des = [float(v_des)]
        if kp is not None:
            msg.kp = kp
        if kd is not None:
            msg.kd = kd
        if t_ff is not None:
            msg.t_ff = [float(t_ff)]
        if mode is not None:
            msg.mode = mode
        self._pub_control_right.publish(msg)

    # ---------- 目标层控制: motion_target/target_position_gripper_* ----------

    def set_target_position_left(self, position: float) -> None:
        """发布左夹爪目标位置 (target_position_gripper_left)，0–100，由夹爪控制节点转发。"""
        position = max(GRIPPER_POSITION_MIN, min(GRIPPER_POSITION_MAX, position))
        msg = JointState()
        msg.header.stamp = self._node.get_clock().now().to_msg()
        msg.header.frame_id = ''
        msg.position = [float(position)]
        self._pub_target_left.publish(msg)

    def set_target_position_right(self, position: float) -> None:
        """发布右夹爪目标位置 (target_position_gripper_right)，0–100。"""
        position = max(GRIPPER_POSITION_MIN, min(GRIPPER_POSITION_MAX, position))
        msg = JointState()
        msg.header.stamp = self._node.get_clock().now().to_msg()
        msg.header.frame_id = ''
        msg.position = [float(position)]
        self._pub_target_right.publish(msg)
