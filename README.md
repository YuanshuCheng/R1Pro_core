# R1Pro_core

Galaxea R1 Pro 机器人封装框架 (ROS 2 Humble)，参考 [R1 Pro 软件介绍 ROS 2](https://docs.galaxea-dynamics.com/zh/Guide/R1Pro/software_introduction/ros2/R1Pro_Software_Introduction_ROS2/)。

## 模块与类

基础控制使用驱动层 topic：`/motion_control/control_*`（hdas_msg/MotorControl），不依赖 R1 Pro Demo 节点。

| 文件 | 类名 | 说明 |
|------|------|------|
| `arm.py` | `Arm` | 反馈；驱动层 control_arm_*；目标层 target_joint_state_arm_*, target_pose_arm_* |
| `torso.py` | `Torso` | 反馈；目标层 target_joint_state_torso, target_speed_torso（control_torso 不可主动发布） |
| `chassis.py` | `Chassis` | 反馈；驱动层 control_chassis；目标层 target_speed_chassis, chassis_acc_limit, brake_mode |
| `gripper.py` | `Gripper` | 反馈；驱动层 control_gripper_*；目标层 target_position_gripper_* |
| `camera.py` | `Camera` | 多路 RGB/深度图像订阅 |
| `lidar.py` | `Lidar` | 底盘左侧雷达点云 |
| `imu.py` | `Imu` | 底盘/躯干 IMU |
| `bms.py` | `Bms` | 电池 BMS (电压/电流/电量) |
| `remote_controller.py` | `RemoteController` | 遥控器摇杆与模式 |
| `robot_interface.py` | `RobotInterface`, `create_robot` | 统一门面与便捷构造 |

## 依赖

- ROS 2 Humble
- `rclpy`, `sensor_msgs`, `geometry_msgs`, `std_msgs`
- 可选：Galaxea SDK 提供的 `hdas_msg`（用于 FeedbackStatus、Bms、ControllerSignalStamped 等），未安装时对应订阅不创建，相关 get 返回 `None`。

## 编译与使用

```bash
# 在 ROS 2 工作空间下
cd /path/to/your_ws
colcon build --packages-select R1Pro_core
source install/setup.bash
```

使用示例（需 HDAS 驱动层正常发布反馈 topic）：

```python
from R1Pro_core import create_robot
import rclpy

node, robot = create_robot()
# 读取
left_arm = robot.arm.get_arm_left_feedback()
# 驱动层控制 (hdas_msg.MotorControl)
robot.arm.control_arm_left(p_des=[0.0]*7, v_des=[3.0]*7, t_ff=[0.0]*7)
robot.gripper.control_gripper_left(p_des=50.0, v_des=10.0)
robot.chassis.control_chassis(p_des=[0.0, 0.0, 0.0], v_des=[0.0, 0.0, 0.0])
rclpy.spin(node)
```

或自行创建节点并传入各模块：

```python
import rclpy
from rclpy.node import Node
from R1Pro_core import Arm, Chassis

rclpy.init()
node = Node('my_node')
arm = Arm(node)
chassis = Chassis(node)
# ...
rclpy.spin(node)
```

## 通信范围与 ROS_DOMAIN_ID

根据官方文档，建议在启动前配置通信范围（如本机或指定 ROS_DOMAIN_ID），避免与局域网内其他 ROS 2 节点冲突。

## 真机测试与文档

- **测试脚本**：见 `R1Pro_test/`，包含各模块单测（驱动层读取、目标层/驱动层写入）。运行方式见 `R1Pro_test/README_测试说明.md`；汇总运行：`python3 R1Pro_test/run_all_tests.py`。
- **测试用例与计划**：`R1Pro_test/测试用例.md`、`R1Pro_test/测试计划.md`、`R1Pro_test/测试情况文档.md`（用于记录 pass/fail）。
- **框架介绍与维护**：`docs/框架介绍与使用说明.md`（框架介绍、使用方式、添加新组件/功能的规范）。

## 后续可扩展

- 各模块内增加更多语义化接口与工具函数。
- 集成规划/避障等库。
- 按需增加 launch 与参数配置。
