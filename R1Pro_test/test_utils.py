"""
R1Pro 测试公共工具：ROS2 初始化、节点创建、超时 spin、结果记录、闭环测试（发送目标/控制量后根据 feedback 判定 PASS/FAIL）。
<<<<<<< HEAD

结束行为：各单模块测试脚本（test_arm、test_gripper、test_chassis、test_torso）在测试结束后，
会将本模块下发的目标/控制量归零，并保持 RESET_HOLD_SEC 秒再退出，避免节点退出后机器人端无指令导致回摆或状态不确定。
=======
>>>>>>> 4ca785bc63e737e7ff565c25b2b806ff1edc8d97
"""
from __future__ import annotations

import sys
import time
from typing import Callable, Any

import rclpy
from rclpy.node import Node
from rclpy.executors import SingleThreadedExecutor

# 尝试导入框架（需已 source install/setup.bash 或 PYTHONPATH）
try:
    from R1Pro_core import create_robot
    from R1Pro_core.robot_interface import RobotInterface
except ImportError:
    create_robot = None
    RobotInterface = None

# ---------- 闭环测试用默认容差（可按模块覆盖） ----------
# 关节位置 (rad)，约 2.9°
DEFAULT_JOINT_POSITION_TOLERANCE = 0.05
# 夹爪位置 (mm, 0–100)
DEFAULT_GRIPPER_POSITION_TOLERANCE = 5.0
# 底盘线速度 (m/s)、角速度 (rad/s)，用于“目标为零”时判定反馈接近零
DEFAULT_CHASSIS_VELOCITY_TOLERANCE = 0.15
DEFAULT_CHASSIS_OMEGA_TOLERANCE = 0.2
# 闭环等待时间：发送目标/控制量后等待机器人跟随
DEFAULT_CLOSED_LOOP_WAIT_SEC = 5.0
# 闭环前先 spin 一段时间以拿到有效 feedback
DEFAULT_INITIAL_SPIN_SEC = 2.0
<<<<<<< HEAD
# 测试结束前「归零」后保持时长，使机器人收到零位指令后再退出，避免节点退出后无指令导致回摆
RESET_HOLD_SEC = 1.5
=======
>>>>>>> 4ca785bc63e737e7ff565c25b2b806ff1edc8d97


def init_and_create_robot(node_name: str = 'r1pro_test_node'):
    """初始化 ROS2 并创建节点与 RobotInterface。若未 init 则先 init。"""
    if create_robot is None:
        raise ImportError('请先安装并 source R1Pro_core（如 source install/setup.bash）')
    if not rclpy.ok():
        rclpy.init()
    node, robot = create_robot(node_name)
    return node, robot


def spin_for_seconds(node: Node, seconds: float, executor: SingleThreadedExecutor | None = None):
    """在指定秒数内 spin 节点以接收话题数据。"""
    if executor is None:
        executor = SingleThreadedExecutor()
        executor.add_node(node)
    end = time.monotonic() + seconds
    while time.monotonic() < end and rclpy.ok():
        executor.spin_once(timeout_sec=0.1)


def record_result(case_name: str, passed: bool, message: str = ''):
    """记录单条测试结果并打印。"""
    status = 'PASS' if passed else 'FAIL'
    line = f'  [{status}] {case_name}'
    if message:
        line += f' — {message}'
    print(line)
    return passed


def run_driver_read_test(
    node: Node,
    robot: RobotInterface,
    wait_sec: float,
    check_fn: Callable[[], bool],
    case_name: str,
) -> bool:
    """
    执行驱动层读取测试：spin 一段时间后执行 check_fn，根据结果记录 PASS/FAIL。
    check_fn 应使用 robot 读取数据并返回 True/False。
    """
    spin_for_seconds(node, wait_sec)
    try:
        passed = check_fn()
        return record_result(case_name, passed)
    except Exception as e:
        return record_result(case_name, False, str(e))


def run_target_test(
    run_fn: Callable[[], None],
    case_name: str,
) -> bool:
    """
    执行目标层/驱动层写入测试：执行 run_fn（如 set_target_*），无异常即 PASS。
    不实际 spin，仅检查接口可调用、发布不抛错。
    """
    try:
        run_fn()
        return record_result(case_name, True)
    except Exception as e:
        return record_result(case_name, False, str(e))


def run_closed_loop_test(
    node: Node,
    robot: 'RobotInterface',
    initial_spin_sec: float,
    send_fn: Callable[['RobotInterface'], Any],
    wait_after_sec: float,
    check_fn: Callable[['RobotInterface', Any], bool],
    case_name: str,
) -> bool:
    """
    闭环测试：先 spin 一段时间获取反馈，再发送目标/控制量，等待后根据 feedback 判定是否到达或跟随目标。

    - initial_spin_sec: 首次 spin 时长，用于拿到有效 feedback。
    - send_fn(robot): 发送执行量/目标量（可先读 robot 当前状态再下发），返回“预期状态”供校验；返回 None 表示跳过校验（记为 FAIL）。
    - wait_after_sec: 发送后等待时长，给机器人时间执行。
    - check_fn(robot, expected): 根据 robot 的 feedback 与 expected 比较，返回 True 表示到达/跟随目标（PASS）。

    Returns:
        该条用例是否 PASS。
    """
    spin_for_seconds(node, initial_spin_sec)
    try:
        expected = send_fn(robot)
        if expected is None:
            return record_result(case_name, False, 'send_fn 未返回预期值或无法获取当前状态')
        spin_for_seconds(node, wait_after_sec)
        passed = check_fn(robot, expected)
        return record_result(case_name, passed)
    except Exception as e:
        return record_result(case_name, False, str(e))


def positions_near(feedback_positions: list[float], expected: list[float], tolerance: float) -> bool:
    """判断反馈位置与预期是否在容差内（逐元素）。"""
    if len(feedback_positions) != len(expected):
        return False
    return all(abs(a - b) <= tolerance for a, b in zip(feedback_positions, expected))
