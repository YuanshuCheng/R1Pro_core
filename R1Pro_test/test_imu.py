"""
IMU 单模块测试：驱动层读取（底盘 IMU、躯干 IMU）。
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
    node, robot = init_and_create_robot('test_imu_node')
    imu = robot.imu
    results = []

    def check_chassis():
        msg = imu.get_imu_chassis()
        return msg is not None and hasattr(msg, 'orientation')

    def check_torso():
        msg = imu.get_imu_torso()
        return msg is not None and hasattr(msg, 'orientation')

    results.append(run_driver_read_test(
        node, robot, WAIT_SEC,
        check_chassis,
        '驱动层读取: 底盘 IMU /hdas/imu_chassis',
    ))
    results.append(run_driver_read_test(
        node, robot, WAIT_SEC,
        check_torso,
        '驱动层读取: 躯干 IMU /hdas/imu_torso',
    ))

    node.destroy_node()
    rclpy.shutdown()

    passed = sum(results)
    total = len(results)
    print('')
    print(f'[IMU] 合计: {passed}/{total} 通过')
    return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(main())
