"""
躯干 (Torso) 单模块测试：驱动层读取、目标层（关节目标、速度目标）发布。
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import rclpy
from test_utils import (
    init_and_create_robot,
    run_driver_read_test,
    run_target_test,
    run_closed_loop_test,
    positions_near,
    DEFAULT_JOINT_POSITION_TOLERANCE,
    DEFAULT_INITIAL_SPIN_SEC,
    DEFAULT_CLOSED_LOOP_WAIT_SEC,
)
from R1Pro_core.torso import TORSO_JOINT_COUNT, DEFAULT_TORSO_VELOCITY_LIMITS

WAIT_SEC = 3.0
TORSO_JOINT_TOLERANCE = DEFAULT_JOINT_POSITION_TOLERANCE


def main():
    node, robot = init_and_create_robot('test_torso_node')
    torso = robot.torso
    results = []

    # ---------- 驱动层读取 ----------
    def check_torso_feedback():
        msg = torso.get_torso_feedback()
        if msg is None:
            return False
        if len(msg.position) != TORSO_JOINT_COUNT:
            return False
        return True

    results.append(run_driver_read_test(
        node, robot, WAIT_SEC,
        check_torso_feedback,
        '驱动层读取: 躯干关节反馈 /hdas/feedback_torso',
    ))

    # ---------- 目标层：关节目标（基础 + 闭环） ----------
    def pub_joint():
        pos = [0.0] * TORSO_JOINT_COUNT
        torso.set_target_joint_state(pos, velocity=DEFAULT_TORSO_VELOCITY_LIMITS)

    results.append(run_target_test(pub_joint, '目标层(基础): 躯干关节目标 发布'))

    def send_torso_joint_current(r):
        fb = r.torso.get_torso_feedback()
        if fb is None or len(fb.position) != TORSO_JOINT_COUNT:
            return None
        current = list(fb.position)
        r.torso.set_target_joint_state(current, velocity=DEFAULT_TORSO_VELOCITY_LIMITS)
        return current

    def check_torso_joint_reached(r, expected):
        fb = r.torso.get_torso_feedback()
        return fb is not None and positions_near(list(fb.position), expected, TORSO_JOINT_TOLERANCE)

    results.append(run_closed_loop_test(
        node, robot,
        DEFAULT_INITIAL_SPIN_SEC, send_torso_joint_current,
        DEFAULT_CLOSED_LOOP_WAIT_SEC, check_torso_joint_reached,
        '目标层(闭环): 躯干关节目标 反馈到达/保持',
    ))

    # ---------- 目标层：速度目标（基础：发布；闭环：发零速后反馈速度应接近零） ----------
    def pub_speed():
        torso.set_target_speed(v_x=0.0, v_z=0.0, w_pitch=0.0, w_yaw=0.0)

    results.append(run_target_test(pub_speed, '目标层(基础): 躯干速度目标 发布'))

    def send_torso_speed_zero(r):
        r.torso.set_target_speed(v_x=0.0, v_z=0.0, w_pitch=0.0, w_yaw=0.0)
        return (0.0,) * 4  # 期望关节速度接近 0（用 feedback 的 velocity 近似）

    def check_torso_velocity_near_zero(r, _expected):
        fb = r.torso.get_torso_feedback()
        if fb is None or len(fb.velocity) < 4:
            return False
        return all(abs(v) <= 0.2 for v in fb.velocity[:4])

    results.append(run_closed_loop_test(
        node, robot,
        DEFAULT_INITIAL_SPIN_SEC, send_torso_speed_zero,
        DEFAULT_CLOSED_LOOP_WAIT_SEC, check_torso_velocity_near_zero,
        '目标层(闭环): 躯干速度目标零 反馈速度接近零',
    ))

    node.destroy_node()
    rclpy.shutdown()

    passed = sum(results)
    total = len(results)
    print('')
    print(f'[Torso] 合计: {passed}/{total} 通过')
    return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(main())
