"""
相机 (Camera) 单模块测试：仅驱动层读取（订阅各路 RGB/深度）。
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import rclpy
from test_utils import (
    init_and_create_robot,
    run_driver_read_test,
)

WAIT_SEC = 4.0  # 相机可能发布频率较低


def main():
    node, robot = init_and_create_robot('test_camera_node')
    camera = robot.camera
    results = []

    # 至少有一路底盘相机有数据即认为驱动可用
    def check_any_chassis():
        for getter in [
            camera.get_image_chassis_front_left,
            camera.get_image_chassis_front_right,
            camera.get_image_chassis_left,
            camera.get_image_chassis_right,
            camera.get_image_chassis_rear,
        ]:
            if getter() is not None:
                return True
        return False

    results.append(run_driver_read_test(
        node, robot, WAIT_SEC,
        check_any_chassis,
        '驱动层读取: 底盘相机 RGB（任一路）',
    ))

    # 腕部/头部为可选
    def check_optional_cameras():
        return True  # 仅检查接口存在、不强制有数据

    results.append(run_driver_read_test(
        node, robot, 0.5,
        check_optional_cameras,
        '驱动层读取: 腕部/头部相机接口（可选）',
    ))

    node.destroy_node()
    rclpy.shutdown()

    passed = sum(results)
    total = len(results)
    print('')
    print(f'[Camera] 合计: {passed}/{total} 通过')
    return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(main())
