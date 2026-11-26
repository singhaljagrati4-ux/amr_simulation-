import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist


class AMRVelocityTest(Node):

    def __init__(self):
        super().__init__('amr_velocity_test')

        self.publisher = self.create_publisher(
            Twist,
            '/cmd_vel',
            10
        )

        self.get_logger().info(
            'AMR Velocity Publisher Started'
        )

        self.timer = self.create_timer(
            0.1,
            self.publish_velocity
        )

    def publish_velocity(self):

        msg = Twist()

        # Linear velocity (m/s)
        msg.linear.x = 0.2

        # Angular velocity (rad/s)
        msg.angular.z = 0.0

        self.publisher.publish(msg)


def main(args=None):

    rclpy.init(args=args)

    node = AMRVelocityTest()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:
        stop = Twist()
        node.publisher.publish(stop)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
