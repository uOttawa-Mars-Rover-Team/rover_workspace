"""Dummy publisher node for chassis controls."""

import random

from general_interfaces.msg import MotorData, PowerData
import rclpy
from rclpy.node import Node


class ExPublisher(Node):
    """Example publisher node."""

    def __init__(self, node_name: str = 'ex_publisher'):
        """Initialize publisher node."""
        super().__init__(node_name)
        self.get_logger().info(
            f'Started node at: {self.get_fully_qualified_name()}'
        )

        self.pd_publisher = self.create_publisher(PowerData, 'PowerData', 10)
        self.get_logger().info(
            f'Publishing PD messages at: {self.pd_publisher.topic_name}'
        )

        self.md_publisher = self.create_publisher(MotorData, 'MotorData', 10)
        self.get_logger().info(
            f'Publishing MD messages at: {self.md_publisher.topic_name}'
        )

        timer_period = 0.5  # seconds
        self.get_logger().info(f'Publishing data every {timer_period} seconds')
        self.timer = self.create_timer(timer_period, self.timer_callback)

    def timer_callback(self):
        """Publish dummy data periodically."""
        self.publish_pd()
        self.publish_md()

    def publish_pd(self):
        """Publish PowerData message."""
        message = PowerData()
        message.battery_voltage = random.uniform(10.0, 14.0)
        message.total_current = random.uniform(0.0, 20.0)
        self.pd_publisher.publish(message)
        self.get_logger().info(f'Published a PD message: {message}')

    def publish_md(self):
        """Publish MotorData message."""
        message = MotorData()
        message.faults = random.randint(0, 5)
        message.sticky_faults = random.choice(['Right Side', 'Left Side'])
        message.applied_output = random.uniform(-1.0, 1.0)
        message.supply_current = random.uniform(0.0, 15.0)
        self.md_publisher.publish(message)
        self.get_logger().info(f'Published a MD message: {message}')


def main(args=None):
    """Execute main entry point."""
    rclpy.init(args=args)
    publisher = ExPublisher()
    rclpy.spin(publisher)
    publisher.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
