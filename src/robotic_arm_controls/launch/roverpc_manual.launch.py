import launch
import launch_ros


def generate_launch_description():

    # Router node
    m_router = launch_ros.actions.Node(
        package="robotic_arm_controls",
        executable="m_router",
        parameters=[
            {"timeout_delay": 0.1},
            {"serial_dev": "/dev/ttyACM0"},
            {"baudrate": 9600},
            {"read_enable": True},
        ],
        output="screen",
    )
    return launch.LaunchDescription([m_router])
