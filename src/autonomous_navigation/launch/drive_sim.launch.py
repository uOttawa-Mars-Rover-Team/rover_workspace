import os

import xacro
from ament_index_python.packages import get_package_share_directory
from launch_ros.actions import Node

from launch import LaunchDescription
from launch.actions import (
    AppendEnvironmentVariable,
    DeclareLaunchArgument,
    ExecuteProcess,
    IncludeLaunchDescription,
    SetEnvironmentVariable,
)
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import EqualsSubstitution, LaunchConfiguration


def generate_launch_description():
    package_name = "autonomous_navigation"

    # Config and URDF paths
    pkg_path = os.path.join(get_package_share_directory("autonomous_navigation"))
    urdf_file = os.path.join(pkg_path, "urdf", "drive_urdf.urdf")
    joy_config_file = os.path.join(
        get_package_share_directory("autonomous_navigation"),
        "config",
        "f310.config.yaml",
    )
    ekf_config_file = os.path.join(pkg_path, "config/ekf.yaml")
    gz_bridge_config_file = os.path.join(pkg_path, "config/gz_bridge.yaml")
    rviz_config_file = os.path.join(pkg_path, "rviz/nav2_config.rviz")
    twist_mux_config_file = os.path.join(pkg_path, "config/twist_mux.yaml")
    nav2_params_file = os.path.join(pkg_path, "config/nav2_no_map_params.yaml")
    gazebo_world_file = os.path.join(pkg_path, "world/smalltown.world")

    # URDF
    robot_description_config = xacro.process_file(urdf_file)

    # Launch configurations

    # Launch arguments
    joy_id_arg = DeclareLaunchArgument(
        "joy_id",
        default_value="0",
        description="Which gamepad to use (0 = first one plugged in)",
    )
    use_sim_time_arg = DeclareLaunchArgument(
        name="use_sim_time",
        default_value="True",
        description="Flag for node to follow sim clock",
    )
    control_arg = DeclareLaunchArgument(
        name="control",
        default_value="manual",
        choices=["manual", "auto"],
        description="manual: joystick only. auto: Nav2 drives, joystick overrides",
    )
    rviz_config_arg = DeclareLaunchArgument(
        name="rvizconfig",
        default_value=rviz_config_file,
        description="Absolute path to rviz config file",
    )

    # Create a robot_state_publisher node
    robot_state_publisher_node = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        output="screen",
        parameters=[
            {
                "robot_description": robot_description_config.toxml(),
                "use_sim_time": LaunchConfiguration("use_sim_time"),
            }
        ],
    )

    # Spawn the robot into Gazebo from the robot_description topic. The entity
    # name doesn't really matter if you only have a single robot.
    gazebo_spawn_entity_node = Node(
        package="ros_gz_sim",
        executable="create",
        arguments=["-topic", "robot_description", "-name", "rover", "-z", "0.3"],
        output="screen",
    )

    # Bridge the Gazebo clock and the simulated sensors into ROS topics.
    gz_bridge_node = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        parameters=[
            {
                "config_file": gz_bridge_config_file,
                "use_sim_time": LaunchConfiguration("use_sim_time"),
            }
        ],
        output="screen",
    )

    pointcloud_to_scan_node = Node(
        package="pointcloud_to_laserscan",
        executable="pointcloud_to_laserscan_node",
        name="pointcloud_to_scan",
        output="screen",
        remappings=[
            ("cloud_in", "/lidar/points"),
            ("scan", "/scan"),
        ],
        parameters=[
            {
                "target_frame": "base_link",
                "transform_tolerance": 0.1,
                "min_height": 0.43,
                "max_height": 0.8,
                "angle_min": -3.14159,
                "angle_max": 3.14159,
                "angle_increment": 0.0087,
                "range_min": 0.3,
                "range_max": 30.0,
                "use_inf": True,
                "use_sim_time": LaunchConfiguration("use_sim_time"),
            }
        ],
    )

    # Gazebo (gz sim) finds meshes via GZ_SIM_RESOURCE_PATH and the
    # gz_ros2_control system plugin via GZ_SIM_SYSTEM_PLUGIN_PATH.
    ament_share_paths = os.pathsep.join(
        os.path.join(prefix, "share")
        for prefix in os.environ.get("AMENT_PREFIX_PATH", "").split(os.pathsep)
        if prefix
    )
    resource_path_action = AppendEnvironmentVariable(
        "GZ_SIM_RESOURCE_PATH", ament_share_paths
    )
    plugin_path_action = AppendEnvironmentVariable(
        "GZ_SIM_SYSTEM_PLUGIN_PATH",
        os.path.join(os.environ.get("CONDA_PREFIX", "/usr"), "lib"),
    )
    ogre_path_action = AppendEnvironmentVariable(
        "OGRE2_RESOURCE_PATH",
        os.path.join(os.environ.get("CONDA_PREFIX", "/usr"), "lib", "OGRE-Next"),
    )

    # One spawner for both controllers. Two spawners started at the same time
    # race each other and sometimes leave diff_cont unloaded.
    controller_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=["joint_broad", "diff_cont"],
    )

    joy_node = Node(
        package="joy",
        executable="joy_node",
        name="joy_node_sim",
        parameters=[
            {
                "device_id": LaunchConfiguration("joy_id"),
                "deadzone": 0.3,
                "autorepeat_rate": 20.0,
            }
        ],
    )

    teleop_node = Node(
        package="teleop_twist_joy",
        executable="teleop_node",
        name="teleop_twist_joy",
        parameters=[
            joy_config_file,
            {
                "max_speed": 1,
                "speed_levels": 3,
                "publish_stamped_twist": True,
            },
        ],
        remappings=[("cmd_vel", "cmd_vel_teleop")],
    )

    # Picks who drives, exactly like on the real rover: the joystick
    # (/cmd_vel_teleop) beats Nav2 (/cmd_vel_autonomous). The winner goes to
    # the drive controller, which only accepts TwistStamped.
    twist_mux_node = Node(
        package="twist_mux",
        executable="twist_mux",
        parameters=[
            twist_mux_config_file,
            {"use_stamped": True, "use_sim_time": LaunchConfiguration("use_sim_time")},
        ],
        remappings=[("cmd_vel_out", "diff_cont/cmd_vel")],
    )

    # Nav2 only runs in control:=auto. Click "Nav2 Goal" in RViz to send a goal.
    nav2_include = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_path, "launch", "navigation.launch.py")
        ),
        launch_arguments={
            "use_sim_time": LaunchConfiguration("use_sim_time"),
            "params_file": nav2_params_file,
            "autostart": "True",
        }.items(),
        condition=IfCondition(EqualsSubstitution(LaunchConfiguration("control"), "auto")),
    )

    robot_localization_node = Node(
        package="robot_localization",
        executable="ekf_node",
        name="ekf_filter_node",
        output="screen",
        parameters=[
            ekf_config_file,
            {"use_sim_time": LaunchConfiguration("use_sim_time")},
        ],
    )

    rviz_node = Node(
        package="rviz2",
        executable="rviz2",
        name="rviz2",
        output="screen",
        arguments=["-d", LaunchConfiguration("rvizconfig")],
    )

    # Launch them all!
    return LaunchDescription(
        [
            # Keep the simulation on this computer. The sim uses the same topic
            # names as the real rover (/diff_cont/cmd_vel, /cmd_vel_teleop,
            # /cmd_vel_autonomous), so without this a PC on the rover's network
            # would also drive the REAL rover.
            SetEnvironmentVariable("ROS_AUTOMATIC_DISCOVERY_RANGE", "LOCALHOST"),
            joy_id_arg,
            control_arg,
            use_sim_time_arg,
            rviz_config_arg,
            resource_path_action,
            plugin_path_action,
            ogre_path_action,
            # macOS cannot run the gz server and GUI in one process
            # (https://github.com/gazebosim/gz-sim/issues/44), so start them
            # separately; this also works on Linux.
            ExecuteProcess(
                cmd=["gz", "sim", "-s", "-r", gazebo_world_file],
                output="screen",
            ),
            ExecuteProcess(
                cmd=["gz", "sim", "-g"],
                output="screen",
            ),
            gz_bridge_node,
            pointcloud_to_scan_node,
            robot_state_publisher_node,
            gazebo_spawn_entity_node,
            controller_spawner,
            joy_node,
            teleop_node,
            twist_mux_node,
            nav2_include,
            robot_localization_node,
            rviz_node,
        ]
    )
