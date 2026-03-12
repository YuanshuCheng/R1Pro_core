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
# 机械臂（无参数时闭环使用当前值）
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

### 3.1 闭环指定值（arm / torso / chassis / gripper）

arm、torso、chassis、gripper 支持**可选命令行参数**，用于在闭环测试中下发**指定目标值**（不传参数时闭环仍使用零值或当前反馈值）。运行对应脚本时会在开头打印「写法说明」与「可指定值范围」。

| 脚本 | 参数 | 含义 | 可指定值范围 |
|------|------|------|----------------|
| test_arm.py | `--target-left J1,J2,...,J7` | 左臂 7 关节目标 (rad) | 各关节弧度，建议 [-3.15, 3.15]，具体见规格书 |
| test_arm.py | `--target-right J1,J2,...,J7` | 右臂 7 关节目标 (rad) | 同上 |
| test_torso.py | `--target-joint J1,J2,J3,J4` | 躯干 4 关节目标 (rad) | 建议 [-3.15, 3.15] |
| test_torso.py | `--target-speed VX,VZ,WPITCH,WYAW` | 躯干速度 (m/s, m/s, rad/s, rad/s) | v_x v_z ∈ [-0.15, 0.15]，w ∈ [-0.3, 0.3] |
| test_chassis.py | `--target-speed VX,VY,OMEGA` | 底盘速度 vx vy (m/s)、omega (rad/s) | vx vy ∈ [-1.5, 1.5]，omega ∈ [-3, 3] |
| test_gripper.py | `--target-left MM` | 左夹爪行程 (mm) | 0–100，0 闭合 100 张开 |
| test_gripper.py | `--target-right MM` | 右夹爪行程 (mm) | 0–100 |

**写法示例**（数值可用空格或逗号分隔）：

```bash
python3 R1Pro_test/test_arm.py --target-left "0 0 0 0 0 0 0" --target-right "0 0 0 0 0 0 0"
python3 R1Pro_test/test_torso.py --target-joint "0 0 0 0"
python3 R1Pro_test/test_chassis.py --target-speed "0 0 0"
python3 R1Pro_test/test_gripper.py --target-left 50 --target-right 50
```

添加上述参数后，脚本会**额外**执行「闭环指定值」用例：下发给定目标并等待，再根据 feedback 是否到达或保持判定 PASS/FAIL。`run_all_tests.py` 不传参数，因此不会执行这些额外用例。

### 4. 运行全部测试并汇总

```bash
python3 R1Pro_test/run_all_tests.py
```

脚本会依次执行上述各单模块测试，并在最后输出每个模块的 PASS/FAIL 及总通过/失败数。

## 三、测试内容简述

- **驱动层读取**：订阅 HDAS 反馈话题，spin 数秒后检查 `get_*` 返回非空且数据结构正确（如关节数、字段存在）。
- **目标层 / 驱动层控制 — 基础测试**：调用 `set_target_*` 或 `control_*` 发布一次，不校验机器人是否运动，仅校验接口可调用、发布不抛异常。
- **目标层 / 驱动层控制 — 闭环测试**：先发送执行量或目标量（如当前关节角、当前夹爪位置、零速等），等待数秒后读取 feedback，根据**反馈是否到达或保持在该状态**判定 PASS/FAIL。容差与等待时间见 `test_utils.py`。
- **闭环指定值测试**（仅 arm / torso / chassis / gripper）：通过命令行参数传入目标值（如 `--target-left "0 0 0 0 0 0 0"`、`--target-speed "0 0 0"` 等），脚本会额外执行「指定值」闭环用例并校验反馈是否到达；不传参数时闭环仍使用零值或当前值。各脚本启动时会打印指定值写法与可指定值范围。

相机、雷达、IMU、BMS、遥控器仅做读取测试；无遥控器或未接设备时，遥控器测试仍会通过（仅验证接口可调用）。

## 四、结果判定与测试报告

- 每个脚本会在控制台输出每条用例的 `[PASS]` / `[FAIL]` 及模块合计通过数。
- 将运行结果整理到 `测试情况文档.md`（或项目约定的测试报告），记录：日期、环境、每条用例的 pass/fail、以及总 pass/fail 条数。模板见同目录下的测试用例与测试计划文档。

## 五、常见问题

- **收不到反馈**：确认 HDAS 已启动、话题名与文档一致、ROS_DOMAIN_ID 一致、无 ROS_LOCALHOST_ONLY 限制到本机以外的机器。
- **目标层无效果**：目标层依赖对应运控节点（如 joint tracker、夹爪控制、底盘控制），需先启动相应 launch。
- **hdas_msg 未安装**：驱动层控制（MotorControl）与部分状态反馈会跳过或仅做接口存在性检查；需从 Galaxea SDK 安装 `hdas_msg` 后重新测试。
