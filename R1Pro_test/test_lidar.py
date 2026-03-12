"""
激光雷达 (Lidar) 单模块测试：驱动层读取（点云）。
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import rclpy
from test_utils import (
    init_and_create_robot,
    run_driver_read_test,
)

WAIT_SEC = 4.0


def main():
    node, robot = init_and_create_robot('test_lidar_node')
    lidar = robot.lidar
    results = []

    def check_pointcloud():
        msg = lidar.get_pointcloud()
        if msg is None:
            return False
        return hasattr(msg, 'header') and hasattr(msg, 'fields')

    results.append(run_driver_read_test(
        node, robot, WAIT_SEC,
        check_pointcloud,
        '驱动层读取: 底盘左侧雷达 /hdas/lidar_chassis_left',
    ))

    node.destroy_node()
    rclpy.shutdown()

    passed = sum(results)
    total = len(results)
    print('')
    print(f'[Lidar] 合计: {passed}/{total} 通过')
    return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(main())
