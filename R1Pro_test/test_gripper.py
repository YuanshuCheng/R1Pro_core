"""
夹爪 (Gripper) 单模块测试：驱动层读取、目标层发布、驱动层控制发布。
闭环测试默认发当前值；可通过命令行指定目标行程进行「指定值」闭环测试。
<<<<<<< HEAD

结束行为：测试结束后会将左右夹爪目标（目标层行程、驱动层 MotorControl）均归零（0 mm 闭合），
并保持约 1.5 秒再退出，避免节点退出后无指令导致夹爪状态不确定。
=======
>>>>>>> 4ca785bc63e737e7ff565c25b2b806ff1edc8d97
"""
import sys
import os
import argparse
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import rclpy
from test_utils import (
    init_and_create_robot,
    run_driver_read_test,
    run_target_test,
    run_closed_loop_test,
<<<<<<< HEAD
    spin_for_seconds,
    DEFAULT_GRIPPER_POSITION_TOLERANCE,
    DEFAULT_INITIAL_SPIN_SEC,
    DEFAULT_CLOSED_LOOP_WAIT_SEC,
    RESET_HOLD_SEC,
=======
    DEFAULT_GRIPPER_POSITION_TOLERANCE,
    DEFAULT_INITIAL_SPIN_SEC,
    DEFAULT_CLOSED_LOOP_WAIT_SEC,
>>>>>>> 4ca785bc63e737e7ff565c25b2b806ff1edc8d97
)
from R1Pro_core.gripper import GRIPPER_POSITION_MIN, GRIPPER_POSITION_MAX

WAIT_SEC = 3.0
GRIPPER_TOLERANCE = DEFAULT_GRIPPER_POSITION_TOLERANCE
GRIPPER_RANGE = f'行程 (mm) ∈ [{GRIPPER_POSITION_MIN}, {GRIPPER_POSITION_MAX}]，0 闭合 100 张开'


def parse_args():
    p = argparse.ArgumentParser(description='R1Pro 夹爪测试（可选：闭环指定目标行程）')
    p.add_argument(
        '--target-left',
        type=float,
        default=None,
        metavar='MM',
        help=f'左夹爪目标行程 (mm)。不传则闭环使用当前值。范围: {GRIPPER_RANGE}',
    )
    p.add_argument(
        '--target-right',
        type=float,
        default=None,
        metavar='MM',
        help=f'右夹爪目标行程 (mm)。不传则闭环使用当前值。范围: {GRIPPER_RANGE}',
    )
    return p.parse_args()


def print_gripper_usage():
    print('--- 闭环指定值（可选）---')
    print('  不添加参数时：闭环测试使用「当前反馈」作为目标。')
    print('  指定目标时：额外执行「指定值」闭环测试，下发给定行程并校验反馈是否到达。')
    print('  写法示例:')
    print('    python3 test_gripper.py --target-left 50 --target-right 50')
    print('    python3 test_gripper.py --target-left 0  # 仅左夹爪闭合')
    print(f'  可指定值范围: {GRIPPER_RANGE}')
    print()


def main():
    args = parse_args()
    print_gripper_usage()

    target_left = None
    target_right = None
    if args.target_left is not None:
        t = float(args.target_left)
        if not (GRIPPER_POSITION_MIN <= t <= GRIPPER_POSITION_MAX):
            print(f'[错误] --target-left 需在 [{GRIPPER_POSITION_MIN}, {GRIPPER_POSITION_MAX}] 内')
            return 1
        target_left = t
    if args.target_right is not None:
        t = float(args.target_right)
        if not (GRIPPER_POSITION_MIN <= t <= GRIPPER_POSITION_MAX):
            print(f'[错误] --target-right 需在 [{GRIPPER_POSITION_MIN}, {GRIPPER_POSITION_MAX}] 内')
            return 1
        target_right = t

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

    if target_left is not None:
        def send_left_target_specified(r):
            r.gripper.set_target_position_left(target_left)
            return target_left
        results.append(run_closed_loop_test(
            node, robot, DEFAULT_INITIAL_SPIN_SEC, send_left_target_specified,
            DEFAULT_CLOSED_LOOP_WAIT_SEC, check_left_gripper_reached,
            '目标层(闭环指定值): 左夹爪目标 反馈到达',
        ))
    if target_right is not None:
        def send_right_target_specified(r):
            r.gripper.set_target_position_right(target_right)
            return target_right
        results.append(run_closed_loop_test(
            node, robot, DEFAULT_INITIAL_SPIN_SEC, send_right_target_specified,
            DEFAULT_CLOSED_LOOP_WAIT_SEC, check_right_gripper_reached,
            '目标层(闭环指定值): 右夹爪目标 反馈到达',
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

        if target_left is not None:
            def send_control_left_specified(r):
                r.gripper.control_gripper_left(target_left, 10.0)
                return target_left
            results.append(run_closed_loop_test(
                node, robot, DEFAULT_INITIAL_SPIN_SEC, send_control_left_specified,
                DEFAULT_CLOSED_LOOP_WAIT_SEC, check_left_gripper_reached,
                '驱动层控制(闭环指定值): control_gripper_left 反馈到达',
            ))
        if target_right is not None:
            def send_control_right_specified(r):
                r.gripper.control_gripper_right(target_right, 10.0)
                return target_right
            results.append(run_closed_loop_test(
                node, robot, DEFAULT_INITIAL_SPIN_SEC, send_control_right_specified,
                DEFAULT_CLOSED_LOOP_WAIT_SEC, check_right_gripper_reached,
                '驱动层控制(闭环指定值): control_gripper_right 反馈到达',
            ))

<<<<<<< HEAD
    # 测试结束前归零：左右夹爪目标层与驱动层均发 0（闭合），保持一段时间后退出
    gripper.set_target_position_left(GRIPPER_POSITION_MIN)
    gripper.set_target_position_right(GRIPPER_POSITION_MIN)
    if has_motor:
        gripper.control_gripper_left(GRIPPER_POSITION_MIN, 10.0)
        gripper.control_gripper_right(GRIPPER_POSITION_MIN, 10.0)
    spin_for_seconds(node, RESET_HOLD_SEC)

=======
>>>>>>> 4ca785bc63e737e7ff565c25b2b806ff1edc8d97
    node.destroy_node()
    rclpy.shutdown()

    passed = sum(results)
    total = len(results)
    print('')
    print(f'[Gripper] 合计: {passed}/{total} 通过')
    return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(main())
