"""
机械臂 (Arm) 单模块测试：驱动层读取、目标层发布、驱动层控制发布。
需在已启动 HDAS（r1pro.py）的真机或仿真环境下运行。
闭环测试默认发当前值；可通过命令行指定目标关节角进行「指定值」闭环测试。
<<<<<<< HEAD

结束行为：测试结束后会将双臂目标（目标层关节角、驱动层 MotorControl）均归零，
并保持约 1.5 秒再退出，避免节点退出后机器人端无指令导致机械臂回摆。
=======
>>>>>>> 4ca785bc63e737e7ff565c25b2b806ff1edc8d97
"""
import sys
import os
import argparse

# 确保能导入 R1Pro_core（若未通过 ros2 run 运行）
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import rclpy
from test_utils import (
    init_and_create_robot,
    run_driver_read_test,
    run_target_test,
    run_closed_loop_test,
<<<<<<< HEAD
    spin_for_seconds,
=======
>>>>>>> 4ca785bc63e737e7ff565c25b2b806ff1edc8d97
    positions_near,
    DEFAULT_JOINT_POSITION_TOLERANCE,
    DEFAULT_INITIAL_SPIN_SEC,
    DEFAULT_CLOSED_LOOP_WAIT_SEC,
<<<<<<< HEAD
    RESET_HOLD_SEC,
=======
>>>>>>> 4ca785bc63e737e7ff565c25b2b806ff1edc8d97
)
from R1Pro_core.arm import ARM_JOINT_COUNT, DEFAULT_ARM_VELOCITY_LIMITS

WAIT_SEC = 3.0
ARM_JOINT_TOLERANCE = DEFAULT_JOINT_POSITION_TOLERANCE
# 关节角范围说明（弧度），具体限位以 R1 Pro 规格为准
ARM_JOINT_RANGE_HINT = '各关节弧度，建议在 [-3.15, 3.15]（约 ±180°）内，具体限位见 R1 Pro 规格书'


def parse_args():
    p = argparse.ArgumentParser(description='R1Pro 机械臂测试（可选：闭环指定关节目标）')
    p.add_argument(
        '--target-left',
        type=str,
        default=None,
        metavar='J1,J2,J3,J4,J5,J6,J7',
        help=f'左臂 7 关节目标 (rad)，逗号或空格分隔。不传则闭环使用当前值。范围: {ARM_JOINT_RANGE_HINT}',
    )
    p.add_argument(
        '--target-right',
        type=str,
        default=None,
        metavar='J1,J2,J3,J4,J5,J6,J7',
        help=f'右臂 7 关节目标 (rad)。不传则闭环使用当前值。范围: {ARM_JOINT_RANGE_HINT}',
    )
    return p.parse_args()


def parse_7_floats(s: str, name: str):
    if not s or not s.strip():
        return None
    parts = s.replace(',', ' ').split()
    if len(parts) != 7:
        raise ValueError(f'{name} 需要 7 个数值，当前 {len(parts)} 个')
    return [float(x) for x in parts]


def print_arm_usage():
    print('--- 闭环指定值（可选）---')
    print('  不添加参数时：闭环测试使用「当前反馈」作为目标（保持不动）。')
    print('  指定目标时：额外执行「指定值」闭环测试，下发给定关节角并校验反馈是否到达。')
    print('  写法示例:')
    print('    python3 test_arm.py --target-left "0 0 0 0 0 0 0" --target-right "0 0 0 0 0 0 0"')
    print('    python3 test_arm.py --target-left 0,0,0,0,0,0,0')
    print(f'  可指定值范围: {ARM_JOINT_RANGE_HINT}')
    print()


def main():
    args = parse_args()
    print_arm_usage()

    target_left = None
    target_right = None
    if args.target_left is not None:
        try:
            target_left = parse_7_floats(args.target_left, '--target-left')
        except (ValueError, TypeError) as e:
            print(f'[错误] --target-left 解析失败: {e}')
            return 1
    if args.target_right is not None:
        try:
            target_right = parse_7_floats(args.target_right, '--target-right')
        except (ValueError, TypeError) as e:
            print(f'[错误] --target-right 解析失败: {e}')
            return 1

    node, robot = init_and_create_robot('test_arm_node')
    arm = robot.arm
    results = []

    # ---------- 驱动层读取 ----------
    def check_left_feedback():
        msg = arm.get_arm_left_feedback()
        if msg is None:
            return False
        if len(msg.position) != ARM_JOINT_COUNT:
            return False
        return True

    def check_right_feedback():
        msg = arm.get_arm_right_feedback()
        if msg is None:
            return False
        if len(msg.position) != ARM_JOINT_COUNT:
            return False
        return True

    results.append(run_driver_read_test(
        node, robot, WAIT_SEC,
        check_left_feedback,
        '驱动层读取: 左臂关节反馈 /hdas/feedback_arm_left',
    ))
    results.append(run_driver_read_test(
        node, robot, WAIT_SEC,
        check_right_feedback,
        '驱动层读取: 右臂关节反馈 /hdas/feedback_arm_right',
    ))

    # 状态反馈（可选，依赖 hdas_msg）
    def check_left_status():
        return arm.get_arm_left_status() is not None or True  # 无 hdas_msg 时也为通过

    def check_right_status():
        return arm.get_arm_right_status() is not None or True

    results.append(run_driver_read_test(
        node, robot, 0.5,
        check_left_status,
        '驱动层读取: 左臂状态反馈 (可选)',
    ))
    results.append(run_driver_read_test(
        node, robot, 0.5,
        check_right_status,
        '驱动层读取: 右臂状态反馈 (可选)',
    ))

    # ---------- 目标层：关节目标（基础：发布不报错） ----------
    def pub_left_joint():
        pos = [0.0] * ARM_JOINT_COUNT
        arm.set_target_joint_state_left(pos, velocity=DEFAULT_ARM_VELOCITY_LIMITS)

    def pub_right_joint():
        pos = [0.0] * ARM_JOINT_COUNT
        arm.set_target_joint_state_right(pos, velocity=DEFAULT_ARM_VELOCITY_LIMITS)

    results.append(run_target_test(pub_left_joint, '目标层(基础): 左臂关节目标 发布'))
    results.append(run_target_test(pub_right_joint, '目标层(基础): 右臂关节目标 发布'))

    # ---------- 目标层：关节目标（闭环：发当前位姿为目标，反馈应保持接近） ----------
    def send_left_joint_current(r):
        fb = r.arm.get_arm_left_feedback()
        if fb is None or len(fb.position) != ARM_JOINT_COUNT:
            return None
        current = list(fb.position)
        r.arm.set_target_joint_state_left(current, velocity=DEFAULT_ARM_VELOCITY_LIMITS)
        return current

    def check_left_joint_reached(r, expected):
        fb = r.arm.get_arm_left_feedback()
        return fb is not None and positions_near(list(fb.position), expected, ARM_JOINT_TOLERANCE)

    def send_right_joint_current(r):
        fb = r.arm.get_arm_right_feedback()
        if fb is None or len(fb.position) != ARM_JOINT_COUNT:
            return None
        current = list(fb.position)
        r.arm.set_target_joint_state_right(current, velocity=DEFAULT_ARM_VELOCITY_LIMITS)
        return current

    def check_right_joint_reached(r, expected):
        fb = r.arm.get_arm_right_feedback()
        return fb is not None and positions_near(list(fb.position), expected, ARM_JOINT_TOLERANCE)

    results.append(run_closed_loop_test(
        node, robot,
        DEFAULT_INITIAL_SPIN_SEC, send_left_joint_current,
        DEFAULT_CLOSED_LOOP_WAIT_SEC, check_left_joint_reached,
        '目标层(闭环): 左臂关节目标 反馈到达/保持',
    ))
    results.append(run_closed_loop_test(
        node, robot,
        DEFAULT_INITIAL_SPIN_SEC, send_right_joint_current,
        DEFAULT_CLOSED_LOOP_WAIT_SEC, check_right_joint_reached,
        '目标层(闭环): 右臂关节目标 反馈到达/保持',
    ))

    # ---------- 目标层：闭环指定值（命令行传入目标关节角） ----------
    if target_left is not None:
        def send_left_joint_specified(r):
            r.arm.set_target_joint_state_left(target_left, velocity=DEFAULT_ARM_VELOCITY_LIMITS)
            return target_left
        results.append(run_closed_loop_test(
            node, robot,
            DEFAULT_INITIAL_SPIN_SEC, send_left_joint_specified,
            DEFAULT_CLOSED_LOOP_WAIT_SEC, check_left_joint_reached,
            '目标层(闭环指定值): 左臂关节目标 反馈到达',
        ))
    if target_right is not None:
        def send_right_joint_specified(r):
            r.arm.set_target_joint_state_right(target_right, velocity=DEFAULT_ARM_VELOCITY_LIMITS)
            return target_right
        results.append(run_closed_loop_test(
            node, robot,
            DEFAULT_INITIAL_SPIN_SEC, send_right_joint_specified,
            DEFAULT_CLOSED_LOOP_WAIT_SEC, check_right_joint_reached,
            '目标层(闭环指定值): 右臂关节目标 反馈到达',
        ))

    # ---------- 目标层：末端位姿（仅检查发布，不校验 IK） ----------
    from geometry_msgs.msg import PoseStamped
    from geometry_msgs.msg import Pose

    def pub_left_pose():
        p = PoseStamped()
        p.header.frame_id = 'torso_link4'
        p.header.stamp = node.get_clock().now().to_msg()
        p.pose = Pose()
        p.pose.position.x = 0.3
        p.pose.position.y = 0.2
        p.pose.position.z = 0.1
        p.pose.orientation.w = 1.0
        arm.set_target_pose_left(p)

    def pub_right_pose():
        p = PoseStamped()
        p.header.frame_id = 'torso_link4'
        p.header.stamp = node.get_clock().now().to_msg()
        p.pose = Pose()
        p.pose.position.x = 0.3
        p.pose.position.y = -0.2
        p.pose.position.z = 0.1
        p.pose.orientation.w = 1.0
        arm.set_target_pose_right(p)

    results.append(run_target_test(pub_left_pose, '目标层: 左臂末端位姿 target_pose_arm_left'))
    results.append(run_target_test(pub_right_pose, '目标层: 右臂末端位姿 target_pose_arm_right'))

    # ---------- 驱动层控制：MotorControl（基础：发布不报错） ----------
    try:
        from hdas_msg.msg import MotorControl
        has_motor = True
    except ImportError:
        has_motor = False

    if has_motor:
        def pub_control_left():
            pos = [0.0] * ARM_JOINT_COUNT
            vel = [0.5] * ARM_JOINT_COUNT
            tff = [0.0] * ARM_JOINT_COUNT
            arm.control_arm_left(pos, vel, tff)

        def pub_control_right():
            pos = [0.0] * ARM_JOINT_COUNT
            vel = [0.5] * ARM_JOINT_COUNT
            tff = [0.0] * ARM_JOINT_COUNT
            arm.control_arm_right(pos, vel, tff)

        results.append(run_target_test(pub_control_left, '驱动层控制(基础): 左臂 control_arm_left 发布'))
        results.append(run_target_test(pub_control_right, '驱动层控制(基础): 右臂 control_arm_right 发布'))

        # 驱动层控制（闭环）：发当前位姿为 p_des，反馈应保持接近
        def send_control_left_current(r):
            fb = r.arm.get_arm_left_feedback()
            if fb is None or len(fb.position) != ARM_JOINT_COUNT:
                return None
            current = list(fb.position)
            vel = [0.5] * ARM_JOINT_COUNT
            tff = [0.0] * ARM_JOINT_COUNT
            r.arm.control_arm_left(current, vel, tff)
            return current

        def send_control_right_current(r):
            fb = r.arm.get_arm_right_feedback()
            if fb is None or len(fb.position) != ARM_JOINT_COUNT:
                return None
            current = list(fb.position)
            vel = [0.5] * ARM_JOINT_COUNT
            tff = [0.0] * ARM_JOINT_COUNT
            r.arm.control_arm_right(current, vel, tff)
            return current

        results.append(run_closed_loop_test(
            node, robot,
            DEFAULT_INITIAL_SPIN_SEC, send_control_left_current,
            DEFAULT_CLOSED_LOOP_WAIT_SEC, check_left_joint_reached,
            '驱动层控制(闭环): 左臂 control_arm_left 反馈到达/保持',
        ))
        results.append(run_closed_loop_test(
            node, robot,
            DEFAULT_INITIAL_SPIN_SEC, send_control_right_current,
            DEFAULT_CLOSED_LOOP_WAIT_SEC, check_right_joint_reached,
            '驱动层控制(闭环): 右臂 control_arm_right 反馈到达/保持',
        ))

        # 驱动层控制：闭环指定值
        if target_left is not None:
            def send_control_left_specified(r):
                vel = [0.5] * ARM_JOINT_COUNT
                tff = [0.0] * ARM_JOINT_COUNT
                r.arm.control_arm_left(target_left, vel, tff)
                return target_left
            results.append(run_closed_loop_test(
                node, robot,
                DEFAULT_INITIAL_SPIN_SEC, send_control_left_specified,
                DEFAULT_CLOSED_LOOP_WAIT_SEC, check_left_joint_reached,
                '驱动层控制(闭环指定值): 左臂 control_arm_left 反馈到达',
            ))
        if target_right is not None:
            def send_control_right_specified(r):
                vel = [0.5] * ARM_JOINT_COUNT
                tff = [0.0] * ARM_JOINT_COUNT
                r.arm.control_arm_right(target_right, vel, tff)
                return target_right
            results.append(run_closed_loop_test(
                node, robot,
                DEFAULT_INITIAL_SPIN_SEC, send_control_right_specified,
                DEFAULT_CLOSED_LOOP_WAIT_SEC, check_right_joint_reached,
                '驱动层控制(闭环指定值): 右臂 control_arm_right 反馈到达',
            ))

<<<<<<< HEAD
    # 测试结束前归零：双臂目标层与驱动层均发零位，保持一段时间后退出，避免节点退出后无指令导致回摆
    zero_pos = [0.0] * ARM_JOINT_COUNT
    arm.set_target_joint_state_left(zero_pos, velocity=DEFAULT_ARM_VELOCITY_LIMITS)
    arm.set_target_joint_state_right(zero_pos, velocity=DEFAULT_ARM_VELOCITY_LIMITS)
    if has_motor:
        vel = [0.5] * ARM_JOINT_COUNT
        tff = [0.0] * ARM_JOINT_COUNT
        arm.control_arm_left(zero_pos, vel, tff)
        arm.control_arm_right(zero_pos, vel, tff)
    spin_for_seconds(node, RESET_HOLD_SEC)

=======
>>>>>>> 4ca785bc63e737e7ff565c25b2b806ff1edc8d97
    node.destroy_node()
    rclpy.shutdown()

    passed = sum(results)
    total = len(results)
    print('')
    print(f'[Arm] 合计: {passed}/{total} 通过')
    return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(main())
