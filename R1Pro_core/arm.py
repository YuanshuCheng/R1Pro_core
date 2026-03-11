"""
Galaxea R1 Pro 机械臂封装。
参考: https://docs.galaxea-dynamics.com/zh/Guide/R1Pro/software_introduction/ros2/R1Pro_Software_Introduction_ROS2/

- 驱动层: 反馈 /hdas/feedback_arm_*（夹爪反馈在 gripper.py）；控制 /motion_control/control_arm_* (MotorControl)
- 目标层: target_joint_state_arm_*, target_pose_arm_*（由 joint tracker / 手臂姿态控制节点转发到 control_arm_*）
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from geometry_msgs.msg import PoseStamped
from std_msgs.msg import Header

try:
    from hdas_msg.msg import FeedbackStatus, MotorControl
except ImportError:
    FeedbackStatus = None
    MotorControl = None


# ---------- 话题名常量 ----------
TOPIC_FEEDBACK_ARM_LEFT = '/hdas/feedback_arm_left'
TOPIC_FEEDBACK_ARM_RIGHT = '/hdas/feedback_arm_right'
TOPIC_FEEDBACK_STATUS_ARM_LEFT = '/hdas/feedback_status_arm_left'
TOPIC_FEEDBACK_STATUS_ARM_RIGHT = '/hdas/feedback_status_arm_right'
TOPIC_CONTROL_ARM_LEFT = '/motion_control/control_arm_left'
TOPIC_CONTROL_ARM_RIGHT = '/motion_control/control_arm_right'
TOPIC_TARGET_JOINT_STATE_ARM_LEFT = '/motion_target/target_joint_state_arm_left'
TOPIC_TARGET_JOINT_STATE_ARM_RIGHT = '/motion_target/target_joint_state_arm_right'
TOPIC_TARGET_POSE_ARM_LEFT = '/motion_target/target_pose_arm_left'
TOPIC_TARGET_POSE_ARM_RIGHT = '/motion_target/target_pose_arm_right'

ARM_JOINT_COUNT = 7
DEFAULT_ARM_VELOCITY_LIMITS = [3.0, 3.0, 3.0, 3.0, 5.0, 5.0, 5.0]
# 文档推荐 A2 机械臂 kp/kd
DEFAULT_ARM_LEFT_KP = [2.0] * 7
DEFAULT_ARM_LEFT_KD = [25.0] * 7
DEFAULT_ARM_RIGHT_KP = [2.0] * 7
DEFAULT_ARM_RIGHT_KD = [25.0] * 7


class Arm:
    """R1 Pro 双臂反馈；驱动层 control_arm_*；目标层 target_joint_state_arm_*, target_pose_arm_*。夹爪反馈见 gripper.py。"""

    def __init__(self, node: Node):
        self._node = node
        self._feedback_arm_left = None
        self._feedback_arm_right = None
        self._feedback_status_arm_left = None
        self._feedback_status_arm_right = None

        self._sub_arm_left = node.create_subscription(
            JointState, TOPIC_FEEDBACK_ARM_LEFT, self._cb_arm_left, 10
        )
        self._sub_arm_right = node.create_subscription(
            JointState, TOPIC_FEEDBACK_ARM_RIGHT, self._cb_arm_right, 10
        )
        if FeedbackStatus is not None:
            self._sub_status_left = node.create_subscription(
                FeedbackStatus, TOPIC_FEEDBACK_STATUS_ARM_LEFT, self._cb_status_left, 10
            )
            self._sub_status_right = node.create_subscription(
                FeedbackStatus, TOPIC_FEEDBACK_STATUS_ARM_RIGHT, self._cb_status_right, 10
            )

        if MotorControl is not None:
            self._pub_control_left = node.create_publisher(
                MotorControl, TOPIC_CONTROL_ARM_LEFT, 10
            )
            self._pub_control_right = node.create_publisher(
                MotorControl, TOPIC_CONTROL_ARM_RIGHT, 10
            )
        else:
            self._pub_control_left = self._pub_control_right = None
        self._pub_target_joint_left = node.create_publisher(
            JointState, TOPIC_TARGET_JOINT_STATE_ARM_LEFT, 10
        )
        self._pub_target_joint_right = node.create_publisher(
            JointState, TOPIC_TARGET_JOINT_STATE_ARM_RIGHT, 10
        )
        self._pub_target_pose_left = node.create_publisher(
            PoseStamped, TOPIC_TARGET_POSE_ARM_LEFT, 10
        )
        self._pub_target_pose_right = node.create_publisher(
            PoseStamped, TOPIC_TARGET_POSE_ARM_RIGHT, 10
        )

    def _cb_arm_left(self, msg: JointState) -> None:
        self._feedback_arm_left = msg

    def _cb_arm_right(self, msg: JointState) -> None:
        self._feedback_arm_right = msg

    def _cb_status_left(self, msg) -> None:
        self._feedback_status_arm_left = msg

    def _cb_status_right(self, msg) -> None:
        self._feedback_status_arm_right = msg

    # ---------- 读取接口 ----------

    def get_arm_left_feedback(self) -> JointState | None:
        """返回左臂关节反馈 (JointState: position[7], velocity[7], effort[7])。"""
        return self._feedback_arm_left

    def get_arm_right_feedback(self) -> JointState | None:
        """返回右臂关节反馈。"""
        return self._feedback_arm_right

    def get_arm_left_status(self):
        """返回左臂状态反馈 (hdas_msg/FeedbackStatus)，未安装 hdas_msg 时为 None。"""
        return self._feedback_status_arm_left

    def get_arm_right_status(self):
        """返回右臂状态反馈。"""
        return self._feedback_status_arm_right

    # ---------- 驱动层控制: /motion_control/control_arm_* (MotorControl) ----------

    def control_arm_left(
        self,
        p_des: list[float],
        v_des: list[float],
        t_ff: list[float],
        kp: list[float] | None = None,
        kd: list[float] | None = None,
        mode: int | None = None,
    ) -> None:
        """
        发布左臂电机控制 (hdas_msg/MotorControl)。

        Args:
            p_des: [关节1~7目标位置] (rad)。
            v_des: [关节1~7速度上限] (rad/s)。
            t_ff: [关节1~7前馈力矩]。
            kp: 手臂电机 kp，可选，默认文档推荐值。
            kd: 手臂电机 kd，可选。
            mode: 模式，可选。
        """
        if self._pub_control_left is None:
            self._node.get_logger().warn('hdas_msg.MotorControl 未安装，无法发布 control_arm_left')
            return
        if len(p_des) != ARM_JOINT_COUNT or len(v_des) != ARM_JOINT_COUNT or len(t_ff) != ARM_JOINT_COUNT:
            raise ValueError(f'p_des/v_des/t_ff 均需 {ARM_JOINT_COUNT} 个元素')
        msg = MotorControl()
        msg.header.stamp = self._node.get_clock().now().to_msg()
        msg.header.frame_id = ''
        msg.p_des = list(p_des)
        msg.v_des = list(v_des)
        msg.t_ff = list(t_ff)
        msg.kp = list(kp) if kp is not None else DEFAULT_ARM_LEFT_KP
        msg.kd = list(kd) if kd is not None else DEFAULT_ARM_LEFT_KD
        if mode is not None:
            msg.mode = mode
        self._pub_control_left.publish(msg)

    def control_arm_right(
        self,
        p_des: list[float],
        v_des: list[float],
        t_ff: list[float],
        kp: list[float] | None = None,
        kd: list[float] | None = None,
        mode: int | None = None,
    ) -> None:
        """
        发布右臂电机控制 (hdas_msg/MotorControl)。

        Args:
            p_des: [关节1~7目标位置] (rad)。
            v_des: [关节1~7速度上限] (rad/s)。
            t_ff: [关节1~7前馈力矩]。
            kp: 手臂电机 kp，可选。
            kd: 手臂电机 kd，可选。
            mode: 模式，可选。
        """
        if self._pub_control_right is None:
            self._node.get_logger().warn('hdas_msg.MotorControl 未安装，无法发布 control_arm_right')
            return
        if len(p_des) != ARM_JOINT_COUNT or len(v_des) != ARM_JOINT_COUNT or len(t_ff) != ARM_JOINT_COUNT:
            raise ValueError(f'p_des/v_des/t_ff 均需 {ARM_JOINT_COUNT} 个元素')
        msg = MotorControl()
        msg.header.stamp = self._node.get_clock().now().to_msg()
        msg.header.frame_id = ''
        msg.p_des = list(p_des)
        msg.v_des = list(v_des)
        msg.t_ff = list(t_ff)
        msg.kp = list(kp) if kp is not None else DEFAULT_ARM_RIGHT_KP
        msg.kd = list(kd) if kd is not None else DEFAULT_ARM_RIGHT_KD
        if mode is not None:
            msg.mode = mode
        self._pub_control_right.publish(msg)

    # ---------- 目标层控制: motion_target/target_joint_state_arm_*, target_pose_arm_* ----------

    def set_target_joint_state_left(
        self,
        position: list[float],
        velocity: list[float] | None = None,
        header: Header | None = None,
    ) -> None:
        """
        发布左臂关节目标 (target_joint_state_arm_left)，由 joint tracker 转发到 control_arm_left。

        Args:
            position: 7 个关节目标位置 (rad)。
            velocity: 7 个关节速度上限 (rad/s)，可选；默认 DEFAULT_ARM_VELOCITY_LIMITS。
            header: 可选。
        """
        if len(position) != ARM_JOINT_COUNT:
            raise ValueError(f'position 需为 {ARM_JOINT_COUNT} 个元素')
        vel = velocity if velocity is not None else DEFAULT_ARM_VELOCITY_LIMITS
        if len(vel) != ARM_JOINT_COUNT:
            raise ValueError(f'velocity 需为 {ARM_JOINT_COUNT} 个元素')
        msg = JointState()
        if header is not None:
            msg.header = header
        else:
            msg.header.stamp = self._node.get_clock().now().to_msg()
            msg.header.frame_id = ''
        msg.position = list(position)
        msg.velocity = list(vel)
        self._pub_target_joint_left.publish(msg)

    def set_target_joint_state_right(
        self,
        position: list[float],
        velocity: list[float] | None = None,
        header: Header | None = None,
    ) -> None:
        """发布右臂关节目标 (target_joint_state_arm_right)。"""
        if len(position) != ARM_JOINT_COUNT:
            raise ValueError(f'position 需为 {ARM_JOINT_COUNT} 个元素')
        vel = velocity if velocity is not None else DEFAULT_ARM_VELOCITY_LIMITS
        if len(vel) != ARM_JOINT_COUNT:
            raise ValueError(f'velocity 需为 {ARM_JOINT_COUNT} 个元素')
        msg = JointState()
        if header is not None:
            msg.header = header
        else:
            msg.header.stamp = self._node.get_clock().now().to_msg()
            msg.header.frame_id = ''
        msg.position = list(position)
        msg.velocity = list(vel)
        self._pub_target_joint_right.publish(msg)

    def set_target_pose_left(self, pose_stamped: PoseStamped) -> None:
        """发布左臂末端执行器目标位姿 (target_pose_arm_left)，由手臂姿态控制节点转发。位姿为 gripper_link 相对 torso_link4。"""
        self._pub_target_pose_left.publish(pose_stamped)

    def set_target_pose_right(self, pose_stamped: PoseStamped) -> None:
        """发布右臂末端执行器目标位姿 (target_pose_arm_right)。"""
        self._pub_target_pose_right.publish(pose_stamped)
