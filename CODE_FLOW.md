# AMR Simulation Workspace (`amr_simulation_ws`) — Code & Data Flow

This document describes what each package in `amr_simulation_ws` does and how launch files, nodes, plugins, topics, and transforms connect from simulation startup through teleoperation, SLAM mapping, and Nav2 autonomous navigation.

---

## 1. Workspace Package Overview

| Package | Build Type | Responsibility |
| :--- | :--- | :--- |
| `amr_description` | `ament_cmake` | **Robot model, simulation world, launch orchestration, & configs.** Contains the URDF/Xacro model, CAD STL meshes, Gazebo Harmonic world SDF, RViz configs, saved maps, all 5 launch files, and YAML parameters for `ros2_control`, `pointcloud_to_laserscan`, `slam_toolbox`, and `nav2`. |
| `amr_control` | `ament_python` | **Teleoperation & velocity test nodes.** Provides keyboard teleop and fixed-velocity publishers for manual driving during testing or SLAM mapping, plus a standalone kinematics script. |
| `livox_mid360_gz` | `ament_cmake` | **Custom Gazebo Harmonic Livox plugin (WIP).** Builds `livox_mid360_plugin` (`livox_mid360_gz::LivoxMid360Plugin`). Point-cloud generation in `PostUpdate()` is currently a placeholder; the URDF uses Gazebo's built-in `gpu_lidar` sensor instead. |

---

## 2. System & Topic Flow Diagram

```mermaid
flowchart TD
    subgraph SIM["1. Simulation & Actuation (amr_description)"]
        XACRO["urdf/amr.urdf.xacro"] -->|"xacro"| RSP["robot_state_publisher\n(/robot_description, /tf, /tf_static)"]
        WORLD["amr_world.sdf"] --> GZ["Gazebo Harmonic (ros_gz_sim)"]
        XACRO -->|"spawn_robot (after 5s)"| GZ
        GZ -->|"gz_ros2_control"| CM["controller_manager"]
        CM --> JSB["joint_state_broadcaster\n(/joint_states)"]
        CM --> DDC["diff_drive_controller"]
        DDC -->|"odom -> base_footprint TF\n/diff_drive_controller/odom"| TF["TF Tree & Odometry"]
        GZ -->|"/clock (gz.msgs.Clock)"| CLK["clock_bridge (ros_gz_bridge)"]
        GZ -->|"gpu_lidar /livox/points"| LBR["livox_bridge (ros_gz_bridge)"]
        LBR -->|"/livox/points/points (PointCloud2)"| P2L["pointcloud_to_laserscan_node"]
        P2L -->|"/scan (LaserScan)"| SCAN["2D LaserScan"]
    end

    subgraph CTRL["2. Manual Control (amr_control)"]
        TELEOP["teleop_keyboard.py"] -->|"TwistStamped @ 20 Hz"| DDC_CMD["/diff_drive_controller/cmd_vel"]
        VEL["amr_velocity_controller.py"] -->|"TwistStamped @ 10 Hz"| DDC_CMD
        DDC_CMD --> DDC
        TEST["cmd_vel_test.py"] -->|"Twist @ 10 Hz (/cmd_vel)"| SKID["skid_steer_controller.py"]
        SKID -->|"Float64MultiArray"| WVEL["/wheel_velocities\n(standalone / legacy)"]
    end

    subgraph SLAM_NAV["3. Mapping or Autonomous Navigation (amr_description)"]
        SCAN --> SLAM["async_slam_toolbox_node\n(slam.launch.py)"]
        SLAM -->|"map -> odom TF + /map"| MAP_SAVE["map_saver_cli (.yaml / .pgm)"]
        MAP_SAVE --> MS["nav2_map_server\n(map_server.launch.py)"]
        SCAN --> AMCL["nav2_amcl"]
        MS -->|"/map"| AMCL
        AMCL -->|"map -> odom TF"| NAV2["Nav2 Stack (navigation.launch.py)\n(bt_navigator -> planner_server ->\ncontroller_server / behavior_server)"]
        NAV2 -->|"TwistStamped\n(remapped cmd_vel)"| DDC_CMD
    end
```

---

## 3. Package-by-Package Code Flow

### A. `src/amr_description`

#### 1) Robot Definition & Control Hardware (`urdf/amr.urdf.xacro`)
- **Frames & Visuals**: Defines `base_footprint` → `base_link`, fixed CAD mesh links (`battery_link`, `jetson_link`, `livox_cad_link`, `motor_1_link`–`motor_4_link`), and four continuous wheel joints (`front_left_wheel_joint`, `front_right_wheel_joint`, `rear_left_wheel_joint`, `rear_right_wheel_joint`).
- **3D LiDAR Sensor**: Attaches a Gazebo `gpu_lidar` (`livox_mid360`) on `livox_frame`, generating 1024×32 points at 10 Hz on Gazebo topic `/livox/points`.
- **Control Plugin**: Declares `<ros2_control name="GazeboSimSystem">` with velocity command interfaces and position/velocity state interfaces for all four wheel joints, loaded via `gz_ros2_control::GazeboSimROS2ControlPlugin` with `config/controllers.yaml`.

#### 2) Step 1 — Simulation & Bridges (`launch/gazebo.launch.py`)
1. Expands `urdf/amr.urdf.xacro` via `xacro` and starts `robot_state_publisher`.
2. Launches Gazebo Harmonic (`ros_gz_sim/gz_sim.launch.py`) with `amr_world.sdf`.
3. Starts two `ros_gz_bridge` (`parameter_bridge`) nodes:
   - `clock_bridge`: `/clock` (`gz.msgs.Clock` → `rosgraph_msgs/msg/Clock`)
   - `livox_bridge`: `/livox/points/points` (`gz.msgs.PointCloudPacked` → `sensor_msgs/msg/PointCloud2`)
4. Launches `rviz2`.
5. Waits 5 seconds (`TimerAction`), runs `ros_gz_sim create` (`spawn_robot`) to spawn `industrial_amr`, then chains controller startup with `OnProcessExit`:
   - `spawn_robot` exits → spawns `joint_state_broadcaster`
   - `joint_state_broadcaster` exits → spawns `diff_drive_controller`
6. `diff_drive_controller` (configured in `config/controllers.yaml`) drives the left/right wheel pairs in 4-wheel skid-steer configuration, listens for `geometry_msgs/msg/TwistStamped` on `/diff_drive_controller/cmd_vel`, publishes `/diff_drive_controller/odom`, and broadcasts the `odom → base_footprint` TF transform.

#### 3) Step 2 — 3D PointCloud to 2D LaserScan (`launch/pointcloud_to_laserscan.launch.py`)
- Launches `pointcloud_to_laserscan_node` with `config/pointcloud_to_laserscan.yaml` (`target_frame: livox_frame`, `min_height: 0.05`, `max_height: 1.00`).
- Remaps `cloud_in` ← `/livox/points/points` and `scan` → `/scan` (`sensor_msgs/msg/LaserScan`).

#### 4) Step 3 — SLAM Mapping (`launch/slam.launch.py`)
- Launches `slam_toolbox` (`async_slam_toolbox_node`) as a `LifecycleNode` alongside `nav2_lifecycle_manager` (`lifecycle_manager_slam`) using `config/slam/amr_slam.yaml`.
- Consumes `/scan` and `odom → base_footprint` TF; publishes `/map` and `map → odom` TF.
- Maps are saved with `nav2_map_server map_saver_cli` into `maps/` (e.g., `maps/my_map.yaml` / `.pgm`).

#### 5) Step 4 — Standalone Map Server (`launch/map_server.launch.py`)
- Launches `nav2_map_server` (`map_server`) and its dedicated `lifecycle_manager_map` using `config/nav2_params.yaml`.
- Accepts a `map` launch argument (`map:=<filename.yaml>` inside `amr_description/maps/` or a full `.yaml` path, defaulting to `maps/my_map.yaml`), overriding `yaml_filename` at launch time and publishing `/map`.

#### 6) Step 5 — Autonomous Navigation (`launch/navigation.launch.py`)
- Launches the Nav2 nodes configured by `config/nav2_params.yaml` and managed by `lifecycle_manager_navigation`:
  - `amcl`: particle-filter localization using `/scan` and `/map`, broadcasting `map → odom` TF
  - `planner_server`: `NavfnPlanner` (A*) on the global costmap
  - `smoother_server`: `SimpleSmoother` path refinement
  - `controller_server`: `RegulatedPurePursuitController` following the path on the local costmap, remapping `cmd_vel` → `/diff_drive_controller/cmd_vel` (`TwistStamped`)
  - `behavior_server`: recovery behaviors (`spin`, `backup`, `drive_on_heading`, `wait`), remapping `cmd_vel` → `/diff_drive_controller/cmd_vel`
  - `bt_navigator` & `waypoint_follower`: behavior-tree goal execution and waypoint following

---

### B. `src/amr_control`

Console scripts defined in `setup.py`:

| Executable | Source File | Node Name | Subscribes | Publishes | Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `teleop_keyboard` | `amr_control/teleop_keyboard.py` | `amr_teleop_keyboard` | Keyboard (`stdin` raw mode) | `/diff_drive_controller/cmd_vel` (`TwistStamped`, 20 Hz) | Interactive ramped keyboard teleoperation (`i`/`,`/`j`/`l`/`k`). |
| `amr_velocity` | `amr_control/amr_velocity_controller.py` | `amr_velocity_controller` | ROS params (`linear_x`, `angular_z`) | `/diff_drive_controller/cmd_vel` (`TwistStamped`, 10 Hz) | Publishes constant commanded velocities. |
| `velocity_test` | `amr_control/cmd_vel_test.py` | `amr_velocity_test` | — | `/cmd_vel` (`Twist`, 10 Hz) | Test publisher sending `linear.x = 0.2`. |
| `skid_steer` | `amr_control/skid_steer_controller.py` | `skid_steer_controller` | `/cmd_vel` (`Twist`) | `/wheel_velocities` (`Float64MultiArray`) | Standalone 4-wheel kinematics `[FL, FR, RL, RR]` (bypassed when `diff_drive_controller` is active). |

---

### C. `src/livox_mid360_gz`

- `src/livox_mid360_plugin.cpp` implements `livox_mid360_gz::LivoxMid360Plugin` (`gz::sim::System`, `ISystemConfigure`, `ISystemPostUpdate`) and registers it as a Gazebo Harmonic system plugin.
- `Configure()` stores the model entity, creates a `gz::transport::Node`, and logs `"Livox Mid-360 simulation plugin loaded."`.
- `PostUpdate()` is currently empty (`// Point-cloud generation will be implemented next.`), so active LiDAR simulation comes from the `gpu_lidar` block in `src/amr_description/urdf/amr.urdf.xacro`.

---

## 4. Key Topics & TF Tree Summary

### TF Tree
```text
map (slam_toolbox OR nav2_amcl)
 └── odom (diff_drive_controller)
      └── base_footprint (robot_state_publisher)
           └── base_link
                ├── livox_frame
                ├── front_left_wheel_link / front_right_wheel_link
                ├── rear_left_wheel_link / rear_right_wheel_link
                └── battery_link / jetson_link / livox_cad_link / motor_1..4_link
```

### Primary Topics
- `/clock` (`rosgraph_msgs/msg/Clock`) — Gazebo sim time via `clock_bridge`
- `/livox/points/points` (`sensor_msgs/msg/PointCloud2`) — 3D point cloud via `livox_bridge`
- `/scan` (`sensor_msgs/msg/LaserScan`) — 2D slice from `pointcloud_to_laserscan_node`
- `/diff_drive_controller/cmd_vel` (`geometry_msgs/msg/TwistStamped`) — velocity commands from `teleop_keyboard`, `amr_velocity`, `controller_server`, or `behavior_server`
- `/diff_drive_controller/odom` (`nav_msgs/msg/Odometry`) — wheel odometry from `diff_drive_controller`
- `/joint_states` (`sensor_msgs/msg/JointState`) — wheel joint states from `joint_state_broadcaster`
- `/map` (`nav_msgs/msg/OccupancyGrid`) — occupancy map from `slam_toolbox` or `nav2_map_server`
