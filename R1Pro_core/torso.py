"""
Galaxea R1 Pro 躯干封装。
参考: https://docs.galaxea-dynamics.com/zh/Guide/R1Pro/software_introduction/ros2/R1Pro_Software_Introduction_ROS2/

- 驱动层: 反馈 /hdas/feedback_torso。文档注明 /motion_control/control_torso 不可主动发布（由内部节点消费）。
- 躯干控制方式: 应用层不直接发 control_torso，而是发布到 motion_target 层，由 joint tracker 或躯干速度控制节点转发：
  - target_joint_state_torso：关节目标，需 joint tracker 启用躯干 (disable_torso:=false)
  - target_speed_torso：笛卡尔速度目标，需启动躯干速度控制节点 (torso_control_r1.launch.py)，与 joint tracker 躯干二选一
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from geometry_msgs.msg import TwistStamped
from std_msgs.msg import Header

try:
    from hdas_msg.msg import FeedbackStatus
except ImportError:
    FeedbackStatus = None


TOPIC_FEEDBACK_TORSO = '/hdas/feedback_torso'
TOPIC_FEEDBACK_STATUS_TORSO = '/hdas/feedback_status_torso'
TOPIC_TARGET_JOINT_STATE_TORSO = '/motion_target/target_joint_state_torso'
TOPIC_TARGET_SPEED_TORSO = '/motion_target/target_speed_torso'

TORSO_JOINT_COUNT = 4
DEFAULT_TORSO_VELOCITY_LIMITS = [1.5, 1.5, 1.5, 1.5]
TORSO_V_MAX_LINEAR = 0.15   # m/s
TORSO_W_MAX = 0.3           # rad/s


class Torso:
    """
    R1 Pro 躯干：反馈 + 通过 target 层间接控制。
    control_torso 不可主动发布，只能通过 target_joint_state_torso 或 target_speed_torso 控制。
    """

    def __init__(self, node: Node):
        self._node = node
        self._feedback_torso = None
        self._feedback_status_torso = None

        self._sub_torso = node.create_subscription(
            JointState, TOPIC_FEEDBACK_TORSO, self._cb_torso, 10
        )
        if FeedbackStatus is not None:
            self._sub_status = node.create_subscription(
                FeedbackStatus, TOPIC_FEEDBACK_STATUS_TORSO, self._cb_status, 10
            )
        self._pub_target_joint = node.create_publisher(
            JointState, TOPIC_TARGET_JOINT_STATE_TORSO, 10
        )
        self._pub_target_speed = node.create_publisher(
            TwistStamped, TOPIC_TARGET_SPEED_TORSO, 10
        )

    def _cb_torso(self, msg: JointState) -> None:
        self._feedback_torso = msg

    def _cb_status(self, msg) -> None:
        self._feedback_status_torso = msg

    # ---------- 读取接口 ----------

    def get_torso_feedback(self) -> JointState | None:
        """返回躯干关节反馈 (position[4], velocity[4])。"""
        return self._feedback_torso

    def get_torso_status(self):
        """返回躯干状态反馈 (hdas_msg/FeedbackStatus)，未安装 hdas_msg 时为 None。"""
        return self._feedback_status_torso

    # ---------- 控制接口（target 层，由内部节点转发到 control_torso） ----------

    def set_target_joint_state(
        self,
        position: list[float],
        velocity: list[float] | None = None,
        header: Header | None = None,
    ) -> None:
        """
        发布躯干关节目标 (target_joint_state_torso)。
        由 joint tracker 节点接收并转发到 control_torso，需启动时启用躯干：disable_torso:=false。

        Args:
            position: 4 个关节目标位置 (rad)。
            velocity: 4 个关节速度上限 (rad/s)，可选；默认 [1.5, 1.5, 1.5, 1.5]。
            header: 可选。
        """
        if len(position) != TORSO_JOINT_COUNT:
            raise ValueError(f'position 需为 {TORSO_JOINT_COUNT} 个元素')
        vel = velocity if velocity is not None else DEFAULT_TORSO_VELOCITY_LIMITS
        if len(vel) != TORSO_JOINT_COUNT:
            raise ValueError(f'velocity 需为 {TORSO_JOINT_COUNT} 个元素')
        msg = JointState()
        if header is not None:
            msg.header = header
        else:
            msg.header.stamp = self._node.get_clock().now().to_msg()
            msg.header.frame_id = ''
        msg.position = list(position)
        msg.velocity = list(vel)
        self._pub_target_joint.publish(msg)

    def set_target_speed(
        self,
        v_x: float = 0.0,
        v_z: float = 0.0,
        w_pitch: float = 0.0,
        w_yaw: float = 0.0,
        frame_id: str = 'base_link',
    ) -> None:
        """
        发布躯干速度目标 (target_speed_torso)，torso 相对 base_link。
        由躯干速度控制节点接收并转发到 control_torso，需启动：ros2 launch mobiman torso_control_r1.launch.py。
        与 joint tracker 的躯干关节控制不能同时使用（二选一）。

        Args:
            v_x: x 方向线速度 (m/s)，约 [-0.15, 0.15]，正值向前。
            v_z: z 方向线速度 (m/s)，正值向上。
            w_pitch: 绕 y 轴角速度 (rad/s)，约 [-0.3, 0.3]。
            w_yaw: 绕 z 轴角速度 (rad/s)。
            frame_id: TwistStamped 的 header.frame_id。
        """
        msg = TwistStamped()
        msg.header.stamp = self._node.get_clock().now().to_msg()
        msg.header.frame_id = frame_id
        msg.twist.linear.x = max(-TORSO_V_MAX_LINEAR, min(TORSO_V_MAX_LINEAR, v_x))
        msg.twist.linear.z = max(-TORSO_V_MAX_LINEAR, min(TORSO_V_MAX_LINEAR, v_z))
        msg.twist.angular.y = max(-TORSO_W_MAX, min(TORSO_W_MAX, w_pitch))
        msg.twist.angular.z = max(-TORSO_W_MAX, min(TORSO_W_MAX, w_yaw))
        self._pub_target_speed.publish(msg)
