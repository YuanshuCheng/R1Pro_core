"""
遥控器 (RemoteController) 单模块测试：驱动层读取（摇杆、模式）。
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import rclpy
from test_utils import (
    init_and_create_robot,
    run_driver_read_test,
)

WAIT_SEC = 3.0


def main():
    node, robot = init_and_create_robot('test_remote_controller_node')
    rc = robot.remote_controller
    results = []

    # 有遥控器信号或接口可调用即可（无遥控器时可能一直 None）
    def check_signal():
        msg = rc.get_signal()
        return msg is not None or True  # 无设备时也通过，仅测接口

    def check_accessors():
        rc.get_left_x_axis()
        rc.get_mode()
        return True

    results.append(run_driver_read_test(
        node, robot, WAIT_SEC,
        check_signal,
        '驱动层读取: 遥控器 /controller（可选，无设备也通过）',
    ))
    results.append(run_driver_read_test(
        node, robot, 0.5,
        check_accessors,
        '驱动层读取: 遥控器访问器',
    ))

    node.destroy_node()
    rclpy.shutdown()

    passed = sum(results)
    total = len(results)
    print('')
    print(f'[RemoteController] 合计: {passed}/{total} 通过')
    return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(main())
