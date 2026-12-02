# AMR Simulation Workspace (`amr_simulation_ws`)

A ROS 2 (Jazzy) simulation and navigation environment for the Autonomous Mobile Robot (AMR) in Gazebo Harmonic with sensor integration (Livox Mid-360 LiDAR, IMU, cameras), SLAM, and Nav2 autonomous navigation.

---

## 📁 Workspace Packages

| Package | Description |
| :--- | :--- |
| **`amr_description`** | Robot URDF/xacro descriptions, meshes, world files, RViz configs, launch files, and controller/nav parameters. |
| **`amr_control`** | Custom motion control and teleoperation scripts (`skid_steer`, `amr_velocity`, `teleop_keyboard`). |
| **`livox_mid360_gz`** | Gazebo sensor bridge and simulation plugins for the Livox Mid-360 LiDAR. |

---

## 🛠️ Prerequisites & Setup

### 1. Build the Workspace
Before running, build the packages and source the workspace:

```bash
cd ~/amr_simulation_ws
colcon build --symlink-install
```

### 2. Environment Sourcing
> [!IMPORTANT]
> To prevent path collisions with any hardware workspaces (like `amr_ws` or `ws_livox`), ensure your environment cleanly points to `amr_simulation_ws`:

```bash
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH ROS_PACKAGE_PATH
source /opt/ros/jazzy/setup.bash
source ~/amr_simulation_ws/install/setup.bash
```

*(Optional)* Verify that ROS points to this workspace:
```bash
ros2 pkg prefix amr_description
# Expected output: /home/gyrotronics/amr_simulation_ws/install/amr_description
```

---

## 🚀 Launch Instructions

Always execute commands in order across separate terminal tabs.

### Step 1: Launch Gazebo Simulation & RViz
Spawns the AMR inside the simulation world (`amr_world.sdf`), launches `ros2_control` joint and differential/skid controllers, bridges sensor topics, and opens RViz:

```bash
#Terminal 1 
ros2 launch amr_description gazebo.launch.py
#Terminal 2 
ros2 launch amr_description pointcloud_to_laserscan.launch.py

```

---

### Step 2: Teleoperation (Manual Driving)
Drive the robot around to test movement or during SLAM mapping:

```bash
# Terminal 3
ros2 run amr_control teleop_keyboard
```
---

### Step 3: Mapping (SLAM)
To map an unknown environment using `slam_toolbox`:

1. Start the SLAM node:
   ```bash
   ros2 launch amr_description slam.launch.py
   ```
2. Drive the robot around using the teleop keyboard until the area is completely mapped.
3. Save the map using the `nav2_map_server`:
   ```bash
   ros2 run nav2_map_server map_saver_cli -f ~/amr_simulation_ws/src/amr_description/maps/my_map
   ```
### Step 4: Load Map & Autonomous Navigation (Nav2)
Once a map is generated, launch the map server in its own terminal (so you can swap map names easily via `map:=`) and then start the Nav2 stack:

1. **Launch the Map Server** (defaults to `src/amr_description/maps/my_map.yaml`):
   ```bash
   # Default map (my_map.yaml)
   ros2 launch amr_description map_server.launch.py

   # Or specify another map filename inside amr_description/maps/
   ros2 launch amr_description map_server.launch.py map:=amr_world.yaml

   # Or specify a full path to any map .yaml file
   ros2 launch amr_description map_server.launch.py map:=/path/to/your_map.yaml
   ```

2. **Launch Nav2** (AMCL localization, costmaps, global planner, and local controller):
   ```bash
   ros2 launch amr_description navigation.launch.py
   ```

3. **In RViz**:
   - Load `src/amr_description/rviz/amr_nav.rviz` (or set **Fixed Frame** to `map`, add a **Map** display on `/map`, and set **RobotModel → Description Topic → Durability Policy** to `Transient Local`).
   - Use the **2D Pose Estimate** tool to set the initial pose of the AMR.
   - Use the **Nav2 Goal** tool to give target navigation goals to the robot.

---

## ⚙️ Configuration Files

All configuration files are organized in `src/amr_description/config/`:
- `controllers.yaml`: `ros2_control` hardware interface and controller definitions.
- `nav2_params.yaml`: Nav2 stack tuning parameters (costmaps, planner, controller, AMCL).
- `slam/amr_slam.yaml`: SLAM Toolbox configuration.
- `pointcloud_to_laserscan.yaml`: Parameters for 3D pointcloud slicing into 2D laser scans.

---

## 🐛 Troubleshooting

### `file 'gazebo.launch.py' was not found in the share directory of package 'amr_description'`
This happens when ROS resolves another workspace (such as `~/amr_ws`) that has an older or incomplete build of `amr_description`. 
Fix it by running:
```bash
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH ROS_PACKAGE_PATH
source /opt/ros/jazzy/setup.bash
source ~/amr_simulation_ws/install/setup.bash
```

### Map is not loading in RViz
1. Ensure `map_server.launch.py` is running with a valid `.yaml` file (`ros2 topic info /map` should show `Publisher count: 1`).
2. Start `navigation.launch.py` (or `slam.launch.py`) so `amcl` (or `slam_toolbox`) publishes the `map -> odom` transform, and set RViz **Fixed Frame** to `map`.

### Robot model (`RobotModel`) is not loading in RViz
1. **Stop any running hardware bringup (`amr_bringup` from `~/amr_ws`)** or isolate your simulation terminals with `export ROS_DOMAIN_ID=1`. Running hardware and Gazebo simulation on the same ROS domain causes duplicate `/robot_description` publishers and mixes wall-clock `/tf` timestamps with Gazebo sim time (`/clock`), preventing `amcl` from publishing `map -> odom` and breaking TF lookup in RViz.
2. Under **Displays → RobotModel → Description Topic** in RViz, set **Durability Policy** to **`Transient Local`** so RViz receives `/robot_description` latched by `robot_state_publisher`.
3. If **Fixed Frame** is `map`, make sure `navigation.launch.py` is active and use **2D Pose Estimate** so `map -> odom` is published (or set **Fixed Frame** to `odom` when testing without Nav2/SLAM).
