# R1Pro_core 真机测试说明

本文说明如何在 R1 Pro 真机（或已启动 HDAS/驱动与运控节点的仿真环境）上运行本仓库提供的测试脚本，验证框架各模块的**驱动层读取**与**目标层/驱动层写入**是否正常工作。

## 一、环境与前置条件

- **系统**：Ubuntu 22.04，ROS 2 Humble
- **依赖**：已安装并 source 本工程与 Galaxea R1 Pro SDK（含 `hdas_msg`、HDAS 驱动与 mobiman 等）
- **真机**：机器人上电，网络与 ROS 2 通信正常；或使用官方仿真并已启动相应 launch

建议按 [R1 Pro 软件介绍 ROS 2](https://docs.galaxea-dynamics.com/zh/Guide/R1Pro/software_introduction/ros2/R1Pro_Software_Introduction_ROS2/) 完成环境与通信配置（如 `ROS_DOMAIN_ID`、`ROS_LOCALHOST_ONLY` 等）。

## 二、如何运行测试

### 1. 编译与 source 本包

```bash
cd /path/to/R1Pro_core
colcon build --packages-select R1Pro_core
source install/setup.bash
```

### 2. 启动机器人驱动与运控（真机必做）

至少需要启动 HDAS 驱动，部分测试会用到目标层（motion_target），需对应启动 joint tracker、夹爪控制、底盘控制等节点。例如：

```bash
# 驱动层（必须）
ros2 launch HDAS r1pro.py

# 目标层/运控（按需，用于目标层与驱动层写入测试）
# 关节控制（手臂+可选躯干）
ros2 launch mobiman r1_pro_jointTrackerdemo.py
# 夹爪
ros2 launch mobiman r1_gripperController_launch.py robot_type:=R1PRO
# 底盘控制
ros2 launch mobiman r1_pro_chassis_control_launch.py
# 躯干速度控制（与 joint tracker 躯干二选一）
# ros2 launch mobiman torso_control_r1.launch.py
```

### 3. 运行单个模块测试

在工程根目录下执行（保证当前 shell 已 `source install/setup.bash`）：

```bash
# 机械臂
python3 R1Pro_test/test_arm.py

# 躯干
python3 R1Pro_test/test_torso.py

# 底盘
python3 R1Pro_test/test_chassis.py

# 夹爪
python3 R1Pro_test/test_gripper.py

# 相机
python3 R1Pro_test/test_camera.py

# 激光雷达
python3 R1Pro_test/test_lidar.py

# IMU
python3 R1Pro_test/test_imu.py

# BMS
python3 R1Pro_test/test_bms.py

# 遥控器
python3 R1Pro_test/test_remote_controller.py
```

或先进入 `R1Pro_test` 目录并设置 `PYTHONPATH` 后运行：

```bash
cd R1Pro_test
export PYTHONPATH="/path/to/R1Pro_core:$PYTHONPATH"
python3 test_arm.py
# ...
```

### 4. 运行全部测试并汇总

```bash
python3 R1Pro_test/run_all_tests.py
```

脚本会依次执行上述各单模块测试，并在最后输出每个模块的 PASS/FAIL 及总通过/失败数。

## 三、测试内容简述

- **驱动层读取**：订阅 HDAS 反馈话题，spin 数秒后检查 `get_*` 返回非空且数据结构正确（如关节数、字段存在）。
- **目标层 / 驱动层控制 — 基础测试**：调用 `set_target_*` 或 `control_*` 发布一次，不校验机器人是否运动，仅校验接口可调用、发布不抛异常。
- **目标层 / 驱动层控制 — 闭环测试**：先发送执行量或目标量（如当前关节角、当前夹爪位置、零速等），等待数秒后读取 feedback，根据**反馈是否到达或保持在该状态**判定 PASS/FAIL（如关节反馈与目标在容差内、夹爪行程与目标在容差内、底盘速度接近零等）。容差与等待时间见 `test_utils.py` 中常量（如 `DEFAULT_JOINT_POSITION_TOLERANCE`、`DEFAULT_CLOSED_LOOP_WAIT_SEC`）。

相机、雷达、IMU、BMS、遥控器仅做读取测试；无遥控器或未接设备时，遥控器测试仍会通过（仅验证接口可调用）。

## 四、结果判定与测试报告

- 每个脚本会在控制台输出每条用例的 `[PASS]` / `[FAIL]` 及模块合计通过数。
- 将运行结果整理到 `测试情况文档.md`（或项目约定的测试报告），记录：日期、环境、每条用例的 pass/fail、以及总 pass/fail 条数。模板见同目录下的测试用例与测试计划文档。

## 五、常见问题

- **收不到反馈**：确认 HDAS 已启动、话题名与文档一致、ROS_DOMAIN_ID 一致、无 ROS_LOCALHOST_ONLY 限制到本机以外的机器。
- **目标层无效果**：目标层依赖对应运控节点（如 joint tracker、夹爪控制、底盘控制），需先启动相应 launch。
- **hdas_msg 未安装**：驱动层控制（MotorControl）与部分状态反馈会跳过或仅做接口存在性检查；需从 Galaxea SDK 安装 `hdas_msg` 后重新测试。
