"""
夹爪 (Gripper) 单模块测试：驱动层读取、目标层发布、驱动层控制发布。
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
    DEFAULT_GRIPPER_POSITION_TOLERANCE,
    DEFAULT_INITIAL_SPIN_SEC,
    DEFAULT_CLOSED_LOOP_WAIT_SEC,
)

WAIT_SEC = 3.0
GRIPPER_TOLERANCE = DEFAULT_GRIPPER_POSITION_TOLERANCE


def main():
    node, robot = init_and_create_robot('test_gripper_node')
    gripper = robot.gripper
    results = []

    # ---------- 驱动层读取 ----------
    def check_left():
        msg = gripper.get_gripper_left_feedback()
        return msg is not None and len(msg.position) >= 1

    def check_right():
        msg = gripper.get_gripper_right_feedback()
        return msg is not None and len(msg.position) >= 1

    results.append(run_driver_read_test(
        node, robot, WAIT_SEC, check_left,
        '驱动层读取: 左夹爪反馈 /hdas/feedback_gripper_left',
    ))
    results.append(run_driver_read_test(
        node, robot, WAIT_SEC, check_right,
        '驱动层读取: 右夹爪反馈 /hdas/feedback_gripper_right',
    ))

    # ---------- 目标层（基础：发布不报错） ----------
    def pub_left():
        gripper.set_target_position_left(50.0)

    def pub_right():
        gripper.set_target_position_right(50.0)

    results.append(run_target_test(pub_left, '目标层(基础): 左夹爪目标 发布'))
    results.append(run_target_test(pub_right, '目标层(基础): 右夹爪目标 发布'))

    # ---------- 目标层（闭环）：发当前行程为目标，反馈应保持接近 ----------
    def send_left_target_current(r):
        fb = r.gripper.get_gripper_left_feedback()
        if fb is None or len(fb.position) < 1:
            return None
        current = float(fb.position[0])
        r.gripper.set_target_position_left(current)
        return current

    def check_left_gripper_reached(r, expected):
        fb = r.gripper.get_gripper_left_feedback()
        if fb is None or len(fb.position) < 1:
            return False
        return abs(fb.position[0] - expected) <= GRIPPER_TOLERANCE

    def send_right_target_current(r):
        fb = r.gripper.get_gripper_right_feedback()
        if fb is None or len(fb.position) < 1:
            return None
        current = float(fb.position[0])
        r.gripper.set_target_position_right(current)
        return current

    def check_right_gripper_reached(r, expected):
        fb = r.gripper.get_gripper_right_feedback()
        if fb is None or len(fb.position) < 1:
            return False
        return abs(fb.position[0] - expected) <= GRIPPER_TOLERANCE

    results.append(run_closed_loop_test(
        node, robot, DEFAULT_INITIAL_SPIN_SEC, send_left_target_current,
        DEFAULT_CLOSED_LOOP_WAIT_SEC, check_left_gripper_reached,
        '目标层(闭环): 左夹爪目标 反馈到达/保持',
    ))
    results.append(run_closed_loop_test(
        node, robot, DEFAULT_INITIAL_SPIN_SEC, send_right_target_current,
        DEFAULT_CLOSED_LOOP_WAIT_SEC, check_right_gripper_reached,
        '目标层(闭环): 右夹爪目标 反馈到达/保持',
    ))

    # ---------- 驱动层控制（基础 + 闭环） ----------
    try:
        from hdas_msg.msg import MotorControl
        has_motor = True
    except ImportError:
        has_motor = False

    if has_motor:
        def pub_control_left():
            gripper.control_gripper_left(50.0, 10.0)

        def pub_control_right():
            gripper.control_gripper_right(50.0, 10.0)

        results.append(run_target_test(pub_control_left, '驱动层控制(基础): control_gripper_left 发布'))
        results.append(run_target_test(pub_control_right, '驱动层控制(基础): control_gripper_right 发布'))

        def send_control_left_current(r):
            fb = r.gripper.get_gripper_left_feedback()
            if fb is None or len(fb.position) < 1:
                return None
            current = float(fb.position[0])
            r.gripper.control_gripper_left(current, 10.0)
            return current

        def send_control_right_current(r):
            fb = r.gripper.get_gripper_right_feedback()
            if fb is None or len(fb.position) < 1:
                return None
            current = float(fb.position[0])
            r.gripper.control_gripper_right(current, 10.0)
            return current

        results.append(run_closed_loop_test(
            node, robot, DEFAULT_INITIAL_SPIN_SEC, send_control_left_current,
            DEFAULT_CLOSED_LOOP_WAIT_SEC, check_left_gripper_reached,
            '驱动层控制(闭环): control_gripper_left 反馈到达/保持',
        ))
        results.append(run_closed_loop_test(
            node, robot, DEFAULT_INITIAL_SPIN_SEC, send_control_right_current,
            DEFAULT_CLOSED_LOOP_WAIT_SEC, check_right_gripper_reached,
            '驱动层控制(闭环): control_gripper_right 反馈到达/保持',
        ))

    node.destroy_node()
    rclpy.shutdown()

    passed = sum(results)
    total = len(results)
    print('')
    print(f'[Gripper] 合计: {passed}/{total} 通过')
    return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(main())
