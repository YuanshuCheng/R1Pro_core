"""
Galaxea R1 Pro 底盘封装。
参考: https://docs.galaxea-dynamics.com/zh/Guide/R1Pro/software_introduction/ros2/R1Pro_Software_Introduction_ROS2/

- 驱动层: 反馈 /hdas/feedback_chassis; 控制 /motion_control/control_chassis (MotorControl)
- 目标层: target_speed_chassis, chassis_acc_limit, brake_mode（由底盘控制节点转发到 control_chassis）
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from geometry_msgs.msg import TwistStamped
from std_msgs.msg import Bool

try:
    from hdas_msg.msg import FeedbackStatus, MotorControl
except ImportError:
    FeedbackStatus = None
    MotorControl = None


TOPIC_FEEDBACK_CHASSIS = '/hdas/feedback_chassis'
TOPIC_FEEDBACK_STATUS_CHASSIS = '/hdas/feedback_status_chassis'
TOPIC_CONTROL_CHASSIS = '/motion_control/control_chassis'
TOPIC_TARGET_SPEED_CHASSIS = '/motion_target/target_speed_chassis'
TOPIC_CHASSIS_ACC_LIMIT = '/motion_target/chassis_acc_limit'
TOPIC_BRAKE_MODE = '/motion_target/brake_mode'

CHASSIS_JOINT_COUNT = 3  # 左前轮角度, 右前轮角度, 后轮角度 / 线速度
CHASSIS_VX_RANGE = (-1.5, 1.5)
CHASSIS_VY_RANGE = (-1.5, 1.5)
CHASSIS_OMEGA_RANGE = (-3.0, 3.0)
CHASSIS_ACC_X_RANGE = (-2.5, 2.5)
CHASSIS_ACC_Y_RANGE = (-1.0, 1.0)
CHASSIS_ACC_OMEGA_RANGE = (-3.0, 3.0)


class Chassis:
    """R1 Pro 底盘：反馈；驱动层 control_chassis；目标层 target_speed_chassis, chassis_acc_limit, brake_mode。"""

    def __init__(self, node: Node):
        self._node = node
        self._feedback_chassis = None
        self._feedback_status_chassis = None

        self._sub_chassis = node.create_subscription(
            JointState, TOPIC_FEEDBACK_CHASSIS, self._cb_chassis, 10
        )
        if FeedbackStatus is not None:
            self._sub_status = node.create_subscription(
                FeedbackStatus, TOPIC_FEEDBACK_STATUS_CHASSIS, self._cb_status, 10
            )
        if MotorControl is not None:
            self._pub_control = node.create_publisher(
                MotorControl, TOPIC_CONTROL_CHASSIS, 10
            )
        else:
            self._pub_control = None
        self._pub_target_speed = node.create_publisher(
            TwistStamped, TOPIC_TARGET_SPEED_CHASSIS, 10
        )
        self._pub_acc_limit = node.create_publisher(
            TwistStamped, TOPIC_CHASSIS_ACC_LIMIT, 10
        )
        self._pub_brake_mode = node.create_publisher(Bool, TOPIC_BRAKE_MODE, 10)

    def _cb_chassis(self, msg: JointState) -> None:
        self._feedback_chassis = msg

    def _cb_status(self, msg) -> None:
        self._feedback_status_chassis = msg

    def get_chassis_feedback(self) -> JointState | None:
        """返回底盘轮毂与转向电机反馈 (position, velocity)。"""
        return self._feedback_chassis

    def get_chassis_status(self):
        """返回底盘状态反馈 (hdas_msg/FeedbackStatus)，未安装 hdas_msg 时为 None。"""
        return self._feedback_status_chassis

    # ---------- 驱动层控制: /motion_control/control_chassis (MotorControl) ----------

    def control_chassis(
        self,
        p_des: list[float],
        v_des: list[float],
        kp: float | None = None,
        kd: float | None = None,
        t_ff: list[float] | None = None,
        mode: int | None = None,
    ) -> None:
        """
        发布底盘电机控制 (hdas_msg/MotorControl)。
        p_des: [左前轮角度, 右前轮角度, 后轮角度]; v_des: [左前轮线速度, 右前轮线速度, 后轮线速度]。

        Args:
            p_des: 3 个元素。
            v_des: 3 个元素。
            kp: 可选。
            kd: 可选。
            t_ff: 可选。
            mode: 可选。
        """
        if self._pub_control is None:
            self._node.get_logger().warn('hdas_msg.MotorControl 未安装，无法发布 control_chassis')
            return
        if len(p_des) != CHASSIS_JOINT_COUNT or len(v_des) != CHASSIS_JOINT_COUNT:
            raise ValueError(f'p_des/v_des 需 {CHASSIS_JOINT_COUNT} 个元素')
        msg = MotorControl()
        msg.header.stamp = self._node.get_clock().now().to_msg()
        msg.header.frame_id = ''
        msg.p_des = list(p_des)
        msg.v_des = list(v_des)
        if kp is not None:
            msg.kp = kp
        if kd is not None:
            msg.kd = kd
        if t_ff is not None:
            msg.t_ff = list(t_ff)
        if mode is not None:
            msg.mode = mode
        self._pub_control.publish(msg)

    # ---------- 目标层控制: motion_target/target_speed_chassis, chassis_acc_limit, brake_mode ----------

    def set_target_speed(
        self,
        vx: float,
        vy: float,
        omega: float,
        frame_id: str = '',
    ) -> None:
        """
        发布底盘目标速度 (target_speed_chassis)，由底盘控制节点转发到 control_chassis。

        Args:
            vx: 线速度 x (m/s)，约 [-1.5, 1.5]。
            vy: 线速度 y (m/s)。
            omega: 角速度 (rad/s)，约 [-3, 3]。
            frame_id: header.frame_id。
        """
        msg = TwistStamped()
        msg.header.stamp = self._node.get_clock().now().to_msg()
        msg.header.frame_id = frame_id
        msg.twist.linear.x = max(CHASSIS_VX_RANGE[0], min(CHASSIS_VX_RANGE[1], vx))
        msg.twist.linear.y = max(CHASSIS_VY_RANGE[0], min(CHASSIS_VY_RANGE[1], vy))
        msg.twist.angular.z = max(CHASSIS_OMEGA_RANGE[0], min(CHASSIS_OMEGA_RANGE[1], omega))
        self._pub_target_speed.publish(msg)

    def set_acc_limit(
        self,
        acc_x: float = 2.5,
        acc_y: float = 1.0,
        acc_omega: float = 1.0,
        frame_id: str = '',
    ) -> None:
        """发布底盘加速度限制 (chassis_acc_limit)。"""
        msg = TwistStamped()
        msg.header.stamp = self._node.get_clock().now().to_msg()
        msg.header.frame_id = frame_id
        msg.twist.linear.x = max(CHASSIS_ACC_X_RANGE[0], min(CHASSIS_ACC_X_RANGE[1], acc_x))
        msg.twist.linear.y = max(CHASSIS_ACC_Y_RANGE[0], min(CHASSIS_ACC_Y_RANGE[1], acc_y))
        msg.twist.angular.z = max(CHASSIS_ACC_OMEGA_RANGE[0], min(CHASSIS_ACC_OMEGA_RANGE[1], acc_omega))
        self._pub_acc_limit.publish(msg)

    def set_brake_mode(self, brake: bool) -> None:
        """发布制动模式 (brake_mode)。True 进入制动，False 退出。"""
        msg = Bool()
        msg.data = bool(brake)
        self._pub_brake_mode.publish(msg)
