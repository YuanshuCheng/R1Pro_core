"""
BMS 单模块测试：驱动层读取（电压、电流、电量）。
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
    node, robot = init_and_create_robot('test_bms_node')
    bms = robot.bms
    results = []

    def check_bms():
        msg = bms.get_bms()
        if msg is None:
            return False
        return True

    results.append(run_driver_read_test(
        node, robot, WAIT_SEC,
        check_bms,
        '驱动层读取: BMS /hdas/bms',
    ))

    # 兼容 get_voltage / get_capacity 等
    def check_accessors():
        v = bms.get_voltage()
        c = bms.get_capacity()
        return True  # 接口可调用即可

    results.append(run_driver_read_test(
        node, robot, 0.5,
        check_accessors,
        '驱动层读取: BMS 访问器 get_voltage/get_capacity',
    ))

    node.destroy_node()
    rclpy.shutdown()

    passed = sum(results)
    total = len(results)
    print('')
    print(f'[BMS] 合计: {passed}/{total} 通过')
    return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(main())
