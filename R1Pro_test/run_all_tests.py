"""
在真机或仿真环境下依次运行各单模块测试，汇总 pass/fail。
使用方式（在工程根目录且已 source install/setup.bash）：
  python3 R1Pro_test/run_all_tests.py
  或
  ros2 run R1Pro_core run_all_tests  # 若在 setup.py 中注册了 entry_point
"""
import sys
import os
import subprocess

# 测试脚本列表（模块名，不含 .py）
TESTS = [
    'test_arm',
    'test_torso',
    'test_chassis',
    'test_gripper',
    'test_camera',
    'test_lidar',
    'test_imu',
    'test_bms',
    'test_remote_controller',
]


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.dirname(script_dir)
    os.chdir(root_dir)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    if root_dir not in sys.path:
        sys.path.insert(0, root_dir)

    results = {}
    for name in TESTS:
        mod = name
        path = os.path.join(script_dir, name + '.py')
        if not os.path.isfile(path):
            print(f'[SKIP] {name} (file not found)')
            results[name] = None
            continue
        print(f'\n========== {name} ==========')
        ret = subprocess.run(
            [sys.executable, path],
            cwd=root_dir,
            env={**os.environ, 'PYTHONPATH': os.pathsep.join([root_dir, script_dir] + os.environ.get('PYTHONPATH', '').split(os.pathsep))},
        )
        results[name] = ret.returncode == 0

    # 汇总
    print('\n' + '=' * 50)
    print('测试汇总')
    print('=' * 50)
    passed = sum(1 for v in results.values() if v is True)
    failed = sum(1 for v in results.values() if v is False)
    skipped = sum(1 for v in results.values() if v is None)
    for name, ok in results.items():
        if ok is True:
            status = 'PASS'
        elif ok is False:
            status = 'FAIL'
        else:
            status = 'SKIP'
        print(f'  {name}: {status}')
    print('')
    print(f'通过: {passed}, 失败: {failed}, 跳过: {skipped}, 总计: {len(results)}')
    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
