from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import SetEnvironmentVariable
from launch_ros.actions import Node


def generate_launch_description():
    env_vars = [
        SetEnvironmentVariable("ENABLE_BUTTON", "4"),
        SetEnvironmentVariable("SPEED_BUTTON", "0"),
        SetEnvironmentVariable("TURN_BUTTON", "2"),
        SetEnvironmentVariable("DPAD_UP", "12"),
        SetEnvironmentVariable("DPAD_DOWN", "13"),
        SetEnvironmentVariable("DPAD_LEFT", "14"),
        SetEnvironmentVariable("DPAD_RIGHT", "15"),
        SetEnvironmentVariable("AXIS_LX", "0"),
        SetEnvironmentVariable("AXIS_LT", "2"),
        SetEnvironmentVariable("AXIS_RT", "5"),
        SetEnvironmentVariable("AXIS_RX", "3"),
        SetEnvironmentVariable("AXIS_RY", "4"),
        SetEnvironmentVariable("DEFAULT_SPEED", "0.7"),
        SetEnvironmentVariable("DEFAULT_TURN", "0.4"),
        SetEnvironmentVariable("MAX_SPEED", "2.0"),
        SetEnvironmentVariable("MIN_SPEED", "0.1"),
        SetEnvironmentVariable("MAX_TURN", "1.5"),
        SetEnvironmentVariable("MIN_TURN", "0.1"),
        SetEnvironmentVariable("SPEED_STEP", "0.1"),
        SetEnvironmentVariable("TURN_STEP", "0.05"),
        SetEnvironmentVariable("RSTICK_DEADZONE", "0.3"),
        SetEnvironmentVariable("OUTPUT_TOPIC", "cmd_vel_teleop"),
        SetEnvironmentVariable("ARM_CMD_TOPIC", "/arm_cmd"),
        SetEnvironmentVariable("JETSON_IP", "192.168.1.201"),
        SetEnvironmentVariable("ARM_INVERT_X", "false"),
        SetEnvironmentVariable("ARM_INVERT_Y", "false"),
    ]

    joy_node = Node(
        package="joy",
        executable="joy_node",
        output="screen",
        parameters=[
            {
                "device_id": 0,
                "deadzone": 0.05,
                "autorepeat_rate": 20.0,
            }
        ],
    )

    controller_node = Node(
        package="chassis_controls",
        executable="controller.py",
        output="screen",
    )

    return LaunchDescription(env_vars + [joy_node, controller_node])
