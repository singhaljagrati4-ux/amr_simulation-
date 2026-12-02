
from geometry_msgs.msg import TwistStamped
import rclpy
from rclpy.node import Node
import rclpy.parameter


class AMRVelocityController(Node):

    def __init__(self):
        super().__init__(
            'amr_velocity_controller',
            parameter_overrides=[
                rclpy.parameter.Parameter(
                    'use_sim_time',
                    rclpy.parameter.Parameter.Type.BOOL,
                    True
                )
            ]
        )

        self.declare_parameter('linear_x', 0.0)
        self.declare_parameter('angular_z', 0.0)

        self.linear_x = float(
            self.get_parameter('linear_x').value
        )
        self.angular_z = float(
            self.get_parameter('angular_z').value
        )

        self.publisher = self.create_publisher(
            TwistStamped,
            '/diff_drive_controller/cmd_vel',
            10
        )

        self.timer = self.create_timer(
            0.1,
            self.publish_velocity
        )

        self.get_logger().info(
            'AMR Python velocity controller started'
        )

    def publish_velocity(self):

        msg = TwistStamped()

        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'base_footprint'

        msg.twist.linear.x = self.linear_x
        msg.twist.angular.z = self.angular_z

        self.publisher.publish(msg)


def main(args=None):

    rclpy.init(args=args)

    node = AMRVelocityController()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        node.get_logger().info('Velocity controller stopped')

    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
