
from geometry_msgs.msg import Twist
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64MultiArray


class SkidSteerController(Node):

    def __init__(self):
        super().__init__('skid_steer_controller')

        # Robot parameters
        self.wheel_radius = 0.0762  # 6-inch wheel
        self.track_width = 0.30     # Temporary value; verify from CAD
        self.max_speed = 1.0

        self.cmd_sub = self.create_subscription(
            Twist,
            '/cmd_vel',
            self.cmd_callback,
            10
        )

        self.wheel_pub = self.create_publisher(
            Float64MultiArray,
            '/wheel_velocities',
            10
        )

        self.get_logger().info(
            'Four-wheel skid-steer controller started'
        )

    def cmd_callback(self, msg):

        linear = max(-self.max_speed,
                     min(self.max_speed, msg.linear.x))

        angular = msg.angular.z

        # Left and right linear velocities
        left_velocity = (
            linear - angular * self.track_width / 2.0
        )

        right_velocity = (
            linear + angular * self.track_width / 2.0
        )

        # Convert linear velocity to angular wheel velocity
        left_wheel = left_velocity / self.wheel_radius
        right_wheel = right_velocity / self.wheel_radius

        output = Float64MultiArray()

        # FL, FR, RL, RR
        output.data = [
            left_wheel,
            right_wheel,
            left_wheel,
            right_wheel
        ]

        self.wheel_pub.publish(output)


def main(args=None):

    rclpy.init(args=args)

    node = SkidSteerController()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
