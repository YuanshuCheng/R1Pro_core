"""
底盘 (Chassis) 单模块测试：驱动层读取、目标层（速度、加速度限制、制动）、驱动层控制发布。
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
    DEFAULT_CHASSIS_VELOCITY_TOLERANCE,
    DEFAULT_CHASSIS_OMEGA_TOLERANCE,
    DEFAULT_INITIAL_SPIN_SEC,
    DEFAULT_CLOSED_LOOP_WAIT_SEC,
)
from R1Pro_core.chassis import CHASSIS_JOINT_COUNT

WAIT_SEC = 3.0
CHASSIS_V_TOL = DEFAULT_CHASSIS_VELOCITY_TOLERANCE
CHASSIS_W_TOL = DEFAULT_CHASSIS_OMEGA_TOLERANCE


def main():
    node, robot = init_and_create_robot('test_chassis_node')
    chassis = robot.chassis
    results = []

    # ---------- 驱动层读取 ----------
    def check_chassis_feedback():
        msg = chassis.get_chassis_feedback()
        if msg is None:
            return False
        if len(msg.position) < CHASSIS_JOINT_COUNT:
            return False
        return True

    results.append(run_driver_read_test(
        node, robot, WAIT_SEC,
        check_chassis_feedback,
        '驱动层读取: 底盘反馈 /hdas/feedback_chassis',
    ))

    # ---------- 目标层（基础） ----------
    def pub_speed():
        chassis.set_target_speed(0.0, 0.0, 0.0)

    def pub_acc_limit():
        chassis.set_acc_limit(2.5, 1.0, 1.0)

    def pub_brake():
        chassis.set_brake_mode(False)

    results.append(run_target_test(pub_speed, '目标层(基础): 底盘目标速度 发布'))
    results.append(run_target_test(pub_acc_limit, '目标层(基础): 底盘加速度限制 发布'))
    results.append(run_target_test(pub_brake, '目标层(基础): 制动模式 发布'))

    # ---------- 目标层（闭环）：发零速，反馈速度应接近零 ----------
    def send_chassis_speed_zero(r):
        r.chassis.set_target_speed(0.0, 0.0, 0.0)
        return (0.0, 0.0, 0.0)  # 期望：velocity 接近 0，仅用于通过 run_closed_loop_test 的 expected 校验

    def check_chassis_velocity_near_zero(r, _expected):
        fb = r.chassis.get_chassis_feedback()
        if fb is None:
            return False
        # position: 3 个轮角; velocity: 文档为线速度+角速度，取前 3 为线速度
        if len(fb.velocity) < 3:
            return False
        vx, vy, vz = fb.velocity[0], fb.velocity[1], fb.velocity[2]
        return abs(vx) <= CHASSIS_V_TOL and abs(vy) <= CHASSIS_V_TOL and abs(vz) <= CHASSIS_V_TOL

    results.append(run_closed_loop_test(
        node, robot,
        DEFAULT_INITIAL_SPIN_SEC, send_chassis_speed_zero,
        DEFAULT_CLOSED_LOOP_WAIT_SEC, check_chassis_velocity_near_zero,
        '目标层(闭环): 底盘目标速度零 反馈速度接近零',
    ))

    # ---------- 驱动层控制（基础 + 闭环，需 hdas_msg） ----------
    try:
        from hdas_msg.msg import MotorControl
        has_motor = True
    except ImportError:
        has_motor = False

    if has_motor:
        def pub_control():
            p_des = [0.0, 0.0, 0.0]
            v_des = [0.0, 0.0, 0.0]
            chassis.control_chassis(p_des, v_des)

        results.append(run_target_test(pub_control, '驱动层控制(基础): control_chassis 发布'))

        # 闭环：发当前轮角为 p_des、零速，反馈位置应保持接近
        def send_control_chassis_current(r):
            fb = r.chassis.get_chassis_feedback()
            if fb is None or len(fb.position) < CHASSIS_JOINT_COUNT:
                return None
            current = list(fb.position[:CHASSIS_JOINT_COUNT])
            v_des = [0.0, 0.0, 0.0]
            r.chassis.control_chassis(current, v_des)
            return current

        def check_chassis_position_reached(r, expected):
            fb = r.chassis.get_chassis_feedback()
            if fb is None or len(fb.position) < len(expected):
                return False
            return all(abs(a - b) <= 0.1 for a, b in zip(fb.position[: len(expected)], expected))

        results.append(run_closed_loop_test(
            node, robot,
            DEFAULT_INITIAL_SPIN_SEC, send_control_chassis_current,
            DEFAULT_CLOSED_LOOP_WAIT_SEC, check_chassis_position_reached,
            '驱动层控制(闭环): control_chassis 反馈到达/保持',
        ))

    node.destroy_node()
    rclpy.shutdown()

    passed = sum(results)
    total = len(results)
    print('')
    print(f'[Chassis] 合计: {passed}/{total} 通过')
    return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(main())
