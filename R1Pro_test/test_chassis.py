"""
底盘 (Chassis) 单模块测试：驱动层读取、目标层（速度、加速度限制、制动）、驱动层控制发布。
闭环测试默认发零速；可通过命令行指定目标速度进行「指定值」闭环测试。
<<<<<<< HEAD

结束行为：测试结束后会将底盘目标速度与驱动层控制归零（零速），
并保持约 1.5 秒再退出，避免节点退出后无指令导致底盘状态不确定。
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
    DEFAULT_CHASSIS_VELOCITY_TOLERANCE,
    DEFAULT_CHASSIS_OMEGA_TOLERANCE,
    DEFAULT_INITIAL_SPIN_SEC,
    DEFAULT_CLOSED_LOOP_WAIT_SEC,
<<<<<<< HEAD
    RESET_HOLD_SEC,
=======
>>>>>>> 4ca785bc63e737e7ff565c25b2b806ff1edc8d97
)
from R1Pro_core.chassis import CHASSIS_JOINT_COUNT

WAIT_SEC = 3.0
CHASSIS_V_TOL = DEFAULT_CHASSIS_VELOCITY_TOLERANCE
CHASSIS_W_TOL = DEFAULT_CHASSIS_OMEGA_TOLERANCE
CHASSIS_SPEED_RANGE = 'vx vy (m/s) ∈ [-1.5, 1.5]；omega (rad/s) ∈ [-3, 3]'


def parse_args():
    p = argparse.ArgumentParser(description='R1Pro 底盘测试（可选：闭环指定目标速度）')
    p.add_argument(
        '--target-speed',
        type=str,
        default=None,
        metavar='VX,VY,OMEGA',
        help=f'底盘目标速度 vx vy (m/s) omega (rad/s)，逗号或空格分隔。不传则闭环使用零速。范围: {CHASSIS_SPEED_RANGE}',
    )
    return p.parse_args()


def parse_3_floats(s: str, name: str):
    if not s or not s.strip():
        return None
    parts = s.replace(',', ' ').split()
    if len(parts) != 3:
        raise ValueError(f'{name} 需要 3 个数值 (vx vy omega)，当前 {len(parts)} 个')
    return [float(x) for x in parts]


def print_chassis_usage():
    print('--- 闭环指定值（可选）---')
    print('  不添加参数时：闭环使用「零速」。')
    print('  指定目标时：额外执行「指定速度」闭环测试，下发 (vx, vy, omega) 并校验有反馈。')
    print('  写法示例:')
    print('    python3 test_chassis.py --target-speed "0 0 0"')
    print('    python3 test_chassis.py --target-speed 0.1,0,0')
    print(f'  可指定值范围: {CHASSIS_SPEED_RANGE}')
    print()


def main():
    args = parse_args()
    print_chassis_usage()

    target_speed = None
    if args.target_speed is not None:
        try:
            target_speed = parse_3_floats(args.target_speed, '--target-speed')
        except (ValueError, TypeError) as e:
            print(f'[错误] --target-speed 解析失败: {e}')
            return 1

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

    if target_speed is not None:
        vx, vy, omega = target_speed[0], target_speed[1], target_speed[2]

        def send_chassis_speed_specified(r):
            r.chassis.set_target_speed(vx, vy, omega)
            return target_speed

        def check_chassis_speed_feedback(r, expected):
            fb = r.chassis.get_chassis_feedback()
            if fb is None or len(fb.velocity) < 3:
                return False
            if expected[0] == 0 and expected[1] == 0 and expected[2] == 0:
                return (abs(fb.velocity[0]) <= CHASSIS_V_TOL and
                        abs(fb.velocity[1]) <= CHASSIS_V_TOL and
                        abs(fb.velocity[2]) <= CHASSIS_V_TOL)
            return True  # 非零目标时仅确认有反馈

        results.append(run_closed_loop_test(
            node, robot,
            DEFAULT_INITIAL_SPIN_SEC, send_chassis_speed_specified,
            DEFAULT_CLOSED_LOOP_WAIT_SEC, check_chassis_speed_feedback,
            '目标层(闭环指定值): 底盘目标速度 反馈',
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

<<<<<<< HEAD
    # 测试结束前归零：底盘目标速度与驱动层均发零速，保持一段时间后退出
    chassis.set_target_speed(0.0, 0.0, 0.0)
    if has_motor:
        fb = chassis.get_chassis_feedback()
        p_des = list(fb.position[:CHASSIS_JOINT_COUNT]) if fb is not None and len(fb.position) >= CHASSIS_JOINT_COUNT else [0.0, 0.0, 0.0]
        chassis.control_chassis(p_des, [0.0, 0.0, 0.0])
    spin_for_seconds(node, RESET_HOLD_SEC)

=======
>>>>>>> 4ca785bc63e737e7ff565c25b2b806ff1edc8d97
    node.destroy_node()
    rclpy.shutdown()

    passed = sum(results)
    total = len(results)
    print('')
    print(f'[Chassis] 合计: {passed}/{total} 通过')
    return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(main())
