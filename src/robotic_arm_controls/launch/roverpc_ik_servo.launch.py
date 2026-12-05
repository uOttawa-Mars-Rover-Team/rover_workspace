import os

import launch
from ament_index_python.packages import get_package_share_directory
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():

    # Include arm_servo.launch.py from arm_controls package
    arm_servo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory("arm_controls"), "launch", "arm_servo.launch.py"
            )
        )
    )

    return launch.LaunchDescription([arm_servo_launch])
