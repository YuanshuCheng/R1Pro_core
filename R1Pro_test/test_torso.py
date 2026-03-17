"""
躯干 (Torso) 单模块测试：驱动层读取、目标层（关节目标、速度目标）发布。
闭环测试默认发当前值/零速；可通过命令行指定目标进行「指定值」闭环测试。
<<<<<<< HEAD

结束行为：测试结束后会将躯干目标（关节目标、速度目标）均归零，
并保持约 1.5 秒再退出，避免节点退出后无指令导致躯干状态不确定。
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
from R1Pro_core.torso import TORSO_JOINT_COUNT, DEFAULT_TORSO_VELOCITY_LIMITS

WAIT_SEC = 3.0
TORSO_JOINT_TOLERANCE = DEFAULT_JOINT_POSITION_TOLERANCE
TORSO_JOINT_RANGE = '4 关节弧度，建议 [-3.15, 3.15]，具体限位见规格书'
TORSO_SPEED_RANGE = 'v_x v_z (m/s) ∈ [-0.15, 0.15]；w_pitch w_yaw (rad/s) ∈ [-0.3, 0.3]'


def parse_args():
    p = argparse.ArgumentParser(description='R1Pro 躯干测试（可选：闭环指定关节/速度目标）')
    p.add_argument(
        '--target-joint',
        type=str,
        default=None,
        metavar='J1,J2,J3,J4',
        help=f'躯干 4 关节目标 (rad)，逗号或空格分隔。不传则闭环使用当前值。范围: {TORSO_JOINT_RANGE}',
    )
    p.add_argument(
        '--target-speed',
        type=str,
        default=None,
        metavar='VX,VZ,WPITCH,WYAW',
        help=f'躯干速度目标: v_x v_z (m/s), w_pitch w_yaw (rad/s)。不传则闭环使用零速。范围: {TORSO_SPEED_RANGE}',
    )
    return p.parse_args()


def parse_4_floats(s: str, name: str):
    if not s or not s.strip():
        return None
    parts = s.replace(',', ' ').split()
    if len(parts) != 4:
        raise ValueError(f'{name} 需要 4 个数值，当前 {len(parts)} 个')
    return [float(x) for x in parts]


def print_torso_usage():
    print('--- 闭环指定值（可选）---')
    print('  不添加参数时：关节闭环使用「当前反馈」；速度闭环使用「零速」。')
    print('  指定目标时：额外执行「指定值」闭环测试。')
    print('  写法示例:')
    print('    关节: python3 test_torso.py --target-joint "0 0 0 0"')
    print('    速度: python3 test_torso.py --target-speed "0 0 0 0"')
    print(f'  关节可指定值范围: {TORSO_JOINT_RANGE}')
    print(f'  速度可指定值范围: {TORSO_SPEED_RANGE}')
    print()


def main():
    args = parse_args()
    print_torso_usage()

    target_joint = None
    target_speed = None
    if args.target_joint is not None:
        try:
            target_joint = parse_4_floats(args.target_joint, '--target-joint')
        except (ValueError, TypeError) as e:
            print(f'[错误] --target-joint 解析失败: {e}')
            return 1
    if args.target_speed is not None:
        try:
            target_speed = parse_4_floats(args.target_speed, '--target-speed')
        except (ValueError, TypeError) as e:
            print(f'[错误] --target-speed 解析失败: {e}')
            return 1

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

    if target_joint is not None:
        def send_torso_joint_specified(r):
            r.torso.set_target_joint_state(target_joint, velocity=DEFAULT_TORSO_VELOCITY_LIMITS)
            return target_joint
        results.append(run_closed_loop_test(
            node, robot,
            DEFAULT_INITIAL_SPIN_SEC, send_torso_joint_specified,
            DEFAULT_CLOSED_LOOP_WAIT_SEC, check_torso_joint_reached,
            '目标层(闭环指定值): 躯干关节目标 反馈到达',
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

    if target_speed is not None:
        v_x, v_z, w_pitch, w_yaw = target_speed[0], target_speed[1], target_speed[2], target_speed[3]

        def send_torso_speed_specified(r):
            r.torso.set_target_speed(v_x=v_x, v_z=v_z, w_pitch=w_pitch, w_yaw=w_yaw)
            return target_speed

        def check_torso_speed_has_feedback(r, _expected):
            # 反馈为关节速度，与笛卡尔目标无直接对应，仅校验有有效反馈
            fb = r.torso.get_torso_feedback()
            return fb is not None and len(fb.velocity) >= 4

        results.append(run_closed_loop_test(
            node, robot,
            DEFAULT_INITIAL_SPIN_SEC, send_torso_speed_specified,
            DEFAULT_CLOSED_LOOP_WAIT_SEC, check_torso_speed_has_feedback,
            '目标层(闭环指定值): 躯干速度目标 下发后有反馈',
        ))

<<<<<<< HEAD
    # 测试结束前归零：躯干关节目标与速度目标均发零，保持一段时间后退出
    zero_joint = [0.0] * TORSO_JOINT_COUNT
    torso.set_target_joint_state(zero_joint, velocity=DEFAULT_TORSO_VELOCITY_LIMITS)
    torso.set_target_speed(v_x=0.0, v_z=0.0, w_pitch=0.0, w_yaw=0.0)
    spin_for_seconds(node, RESET_HOLD_SEC)

=======
>>>>>>> 4ca785bc63e737e7ff565c25b2b806ff1edc8d97
    node.destroy_node()
    rclpy.shutdown()

    passed = sum(results)
    total = len(results)
    print('')
    print(f'[Torso] 合计: {passed}/{total} 通过')
    return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(main())
