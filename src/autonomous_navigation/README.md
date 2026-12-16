# autonomous_navigation

Simulation and autonomous navigation for the rover: URDF/Gazebo models, Nav2
bringup, and EKF sensor fusion (`robot_localization`) for GPS + IMU + odometry.

## Build

```bash
colcon build --packages-select autonomous_navigation
source install/setup.bash
```

## Launch files

| Launch file | What it does |
| --- | --- |
| `launch.py` | RViz + `robot_state_publisher` + `joint_state_publisher` — just view the robot model, no simulation |
| `drive_sim.launch.py` | Gazebo world (`smalltown.world`), virtual rover, simulated 3D lidar, GPS/IMU, joystick, `twist_mux`, RViz. `control:=auto` adds Nav2 |
| `navigation.launch.py` | Nav2 planner/controller/behaviour nodes. **Include-only** — not useful on its own |
| `localization_launch.py` | Nav2 `map_server` + `amcl`. **Include-only** |
| `gps_navsat.launch.py` | Dual-EKF + `navsat_transform` for GPS-based localisation on the real rover |

### View the robot model in RViz

```bash
ros2 launch autonomous_navigation launch.py
```

RViz and the joint state publisher open automatically. If the model does not
appear: **Add** (bottom left) → **RobotModel**, set *Fixed Frame* to `base_link`
and *Description Topic* to `/robot_description`.

Useful arguments: `use_rviz`, `use_robot_state_pub`, `use_joint_state_pub`,
`urdf_file`, `rviz_config_file`.

### Drive around in Gazebo

```bash
ros2 launch autonomous_navigation drive_sim.launch.py
```

The simulated 32-channel lidar publishes a `sensor_msgs/msg/PointCloud2`
message on `/lidar/points`. Its full 90-degree vertical field of
view includes downward returns; the launch filters the converted horizontal
slice above the rover body into a `sensor_msgs/msg/LaserScan` on `/scan`, the
input expected by the current Nav2 costmap configuration. Check either topic
with:

```bash
ros2 topic info /lidar/points
ros2 topic hz /lidar/points
ros2 topic info /scan
ros2 topic hz /scan
```

Who drives is decided by `twist_mux`, with the same priorities as the real
rover: the joystick (`/cmd_vel_teleop`) always beats Nav2
(`/cmd_vel_autonomous`).

| Argument | Values | Meaning |
| --- | --- | --- |
| `control` | `manual` (default), `auto` | `auto` starts Nav2. The joystick still overrides it. |
| `joy_id` | `0` (default), `1`, … | Which gamepad to use, if several are plugged in |

**Joystick:** plug the gamepad into the PC; the launch starts `joy_node`
itself. Hold **L2** (enable) and use the left stick; **L1** is turbo.

**Keyboard** (no gamepad), in a separate terminal:

```bash
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
ros2 run teleop_twist_keyboard teleop_twist_keyboard \
  --ros-args -p stamped:=true -r /cmd_vel:=/cmd_vel_teleop
```

**Autonomous:** `ros2 launch autonomous_navigation drive_sim.launch.py control:=auto`,
then in RViz click **Nav2 Goal** and click a target. The rover plans a path and
drives there. Move the joystick at any time to take over.

> The simulation only talks to nodes on **this computer**
> (`ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`), because it uses the same topic
> names as the real rover. Set the same variable in any other terminal you use
> with the sim (`ros2 topic echo`, keyboard teleop, …), or those terminals will
> not see it.

### GPS localisation on the real rover

```bash
ros2 launch autonomous_navigation gps_navsat.launch.py use_sim_time:=false
```

Runs two EKF nodes (`odom` and `map` frames) plus `navsat_transform`, publishing
`odometry/local` and `odometry/global`. Needs GPS and IMU data — see
[`gps_node`](../gps_node).

## Layout

| Directory | Contents |
| --- | --- |
| `urdf/` | Xacro robot description and Gazebo sensor/control components |
| `config/` | Nav2 params, EKF params (`ekf.yaml`, `dual_ekf_navsat.yaml`), joystick config |
| `world/` | Gazebo worlds (`smalltown.world`, `obstacles.world`) |
| `rviz/` | RViz configs (`urdf_config.rviz`, `nav2_config.rviz`) |
| `meshes/` | Visual and collision meshes |

## Troubleshooting

- **RViz / Gazebo will not open in Docker** — use the noVNC web desktop at
  <http://localhost:6080> (`DISPLAY=:1`).
- **`PackageNotFoundError: nav2_bringup`** — install the Nav2 and
  `robot_localization` dependencies: `rosdep install --from-paths src -i -r -y`.
- **Robot does not move in Gazebo** — check that `/diff_cont/cmd_vel_unstamped`
  has a publisher: `ros2 topic info /diff_cont/cmd_vel_unstamped --verbose`.

Gazebo demo walkthrough this package follows: <https://youtu.be/IjFcr5r0nMs>
