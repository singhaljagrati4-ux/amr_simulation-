#!/usr/bin/env python3

# ====================================================
#  INDUSTRIAL AMR TELEOPERATION (keyboard)
# ====================================================

import select
import sys
import termios
import tty

from geometry_msgs.msg import TwistStamped
import rclpy
from rclpy.node import Node
import rclpy.parameter

# ====================================================
#  SPEED LIMITS
# ====================================================

MAX_LINEAR_VELOCITY = 0.50      # m/s  (hard limit)
MAX_ANGULAR_VELOCITY = 2.00  # rad/s (hard limit)

LINEAR_STEP = 0.05
ANGULAR_STEP = 0.30

LINEAR_RAMP = 0.025
ANGULAR_RAMP = 0.10

PUBLISH_RATE = 20.0             # Hz – how often we publish TwistStamped

# ====================================================
#  HELP MESSAGE
# ====================================================

HELP = """
This node takes keypresses from the keyboard and
publishes TwistStamped messages to the AMR controller.

Works best with a US keyboard layout.

----------------------------------------------------
                  INDUSTRIAL AMR
----------------------------------------------------
Moving around:

                    i
                 FORWARD

            j       k       l
           LEFT    STOP    RIGHT

                    ,
                 REVERSE

----------------------------------------------------
Speed adjustment:

w : Increase maximum linear speed
x : Decrease maximum linear speed

a : Increase maximum angular speed
d : Decrease maximum angular speed

SPACE / k : Stop robot

q : Quit
CTRL-C : Quit
----------------------------------------------------
"""

# ====================================================
#  UTILS
# ====================================================


def constrain(value, minimum, maximum):
    """Clamp *value* between *minimum* and *maximum*."""
    return max(minimum, min(value, maximum))


def make_profile(current, target, step):
    """Linearly ramp current velocity towards *target*."""
    if target > current:
        return min(target, current + step)
    elif target < current:
        return max(target, current - step)
    return target


# ====================================================
#  TELEOP NODE
# ====================================================

class AMRTeleop(Node):
    """Keyboard teleop node publishing TwistStamped."""

    def __init__(self):
        super().__init__(
            'amr_teleop_keyboard',
            parameter_overrides=[
                rclpy.parameter.Parameter(
                    'use_sim_time',
                    rclpy.parameter.Parameter.Type.BOOL,
                    True
                )
            ]
        )

        # -------------------------------------------------
        # Publisher (continuous publishing via a timer)
        # -------------------------------------------------
        self.publisher = self.create_publisher(
            TwistStamped,
            '/diff_drive_controller/cmd_vel',
            10
        )
        self.timer = self.create_timer(1.0 / PUBLISH_RATE, self.publish_velocity)

        # -------------------------------------------------
        # Speed limits (modifiable at runtime via keys)
        # -------------------------------------------------
        self.max_linear = 0.20
        self.max_angular = 0.50

        # -------------------------------------------------
        # Target velocities (set by key presses)
        # -------------------------------------------------
        self.target_linear = 0.0
        self.target_angular = 0.0

        # -------------------------------------------------
        # Current velocities (ramped towards the targets)
        # -------------------------------------------------
        self.current_linear = 0.0
        self.current_angular = 0.0

        # -------------------------------------------------
        # Save original terminal settings to restore later
        # -------------------------------------------------
        self.settings = termios.tcgetattr(sys.stdin)

        self.get_logger().info('Industrial AMR teleoperation initialized')

    # -----------------------------------------------------------------
    #  PUBLISH VELOCITY (called by timer)
    # -----------------------------------------------------------------
    def publish_velocity(self):
        """Publish the *current* velocity as a TwistStamped."""
        # Ramp the current velocities towards the targets
        self.current_linear = make_profile(
            self.current_linear,
            self.target_linear,
            LINEAR_RAMP
        )
        self.current_angular = make_profile(
            self.current_angular,
            self.target_angular,
            ANGULAR_RAMP
        )

        msg = TwistStamped()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'base_footprint'
        msg.twist.linear.x = self.current_linear
        msg.twist.angular.z = self.current_angular

        self.publisher.publish(msg)

    # -----------------------------------------------------------------
    #  STOP ROBOT
    # -----------------------------------------------------------------
    def stop_robot(self):
        """Reset both target and current velocities to zero."""
        self.target_linear = 0.0
        self.target_angular = 0.0
        self.current_linear = 0.0
        self.current_angular = 0.0
        # The next timer tick will publish the zero‑velocity command
        self.publish_velocity()

    # -----------------------------------------------------------------
    #  DISPLAY (full screen help + live status)
    # -----------------------------------------------------------------
    def display(self):
        """Clear the terminal and print help + current speeds."""
        sys.stdout.write('\033[2J\033[H')          # clear screen
        sys.stdout.write(HELP)

        sys.stdout.write(
            f'currently: speed {self.max_linear:.2f} '
            f'turn {self.max_angular:.2f}\n'
        )
        sys.stdout.write(
            f'velocity: linear {self.current_linear:+.3f} m/s | '
            f'angular {self.current_angular:+.3f} rad/s\n'
        )
        is_stopped = self.current_linear == 0.0 and self.current_angular == 0.0
        sys.stdout.write(f'status: {"STOPPED" if is_stopped else "MOVING"}\n')
        sys.stdout.flush()

    # -----------------------------------------------------------------
    #  UPDATE DISPLAY (only the status lines, no full clear)
    # -----------------------------------------------------------------
    def update_display(self):
        """Rewrite the last three lines with the newest status."""
        is_stopped = self.current_linear == 0.0 and self.current_angular == 0.0
        status = 'STOPPED' if is_stopped else 'MOVING'

        # Move cursor up three lines and clear each line
        sys.stdout.write('\033[3A')          # up 3 lines
        sys.stdout.write('\033[2K')          # clear line
        sys.stdout.write(
            f'velocity: linear {self.current_linear:+.3f} m/s | '
            f'angular {self.current_angular:+.3f} rad/s\n'
        )
        sys.stdout.write('\033[2K')
        sys.stdout.write(f'status: {status}\n')
        sys.stdout.flush()

    # -----------------------------------------------------------------
    #  KEY PROCESSING (called from the main loop)
    # -----------------------------------------------------------------
    def process_key(self, key):
        """Adjust target velocities according to the pressed key."""
        # -------------------------------------------------
        # Linear motion keys
        # -------------------------------------------------
        if key == 'i':                           # forward
            self.target_linear = constrain(
                self.target_linear + LINEAR_STEP,
                -self.max_linear,
                self.max_linear
            )
        elif key == ',':                         # reverse
            self.target_linear = constrain(
                self.target_linear - LINEAR_STEP,
                -self.max_linear,
                self.max_linear
            )
        # -------------------------------------------------
        # Angular motion keys
        # -------------------------------------------------
        elif key == 'j':                         # left turn
            self.target_angular = constrain(
                self.target_angular + ANGULAR_STEP,
                -self.max_angular,
                self.max_angular
            )
        elif key == 'l':                         # right turn
            self.target_angular = constrain(
                self.target_angular - ANGULAR_STEP,
                -self.max_angular,
                self.max_angular
            )
        # -------------------------------------------------
        # Stop / reset
        # -------------------------------------------------
        elif key in ('k', ' '):                  # stop
            self.stop_robot()
        # -------------------------------------------------
        # Speed limit adjustments
        # -------------------------------------------------
        elif key == 'w':                         # increase linear max
            self.max_linear = constrain(
                self.max_linear + 0.05,
                0.0,
                MAX_LINEAR_VELOCITY
            )
        elif key == 'x':                         # decrease linear max
            self.max_linear = constrain(
                self.max_linear - 0.05,
                0.0,
                MAX_LINEAR_VELOCITY
            )
        elif key == 'a':                         # increase angular max
            self.max_angular = constrain(
                self.max_angular + 0.10,
                0.0,
                MAX_ANGULAR_VELOCITY
            )
        elif key == 'd':                         # decrease angular max
            self.max_angular = constrain(
                self.max_angular - 0.10,
                0.0,
                MAX_ANGULAR_VELOCITY
            )
        # -------------------------------------------------
        # Quit
        # -------------------------------------------------
        elif key == 'q':
            raise KeyboardInterrupt
        # -------------------------------------------------
        # Unknown key – ignore
        # -------------------------------------------------
        else:
            pass

    # -----------------------------------------------------------------
    #  MAIN RUN LOOP
    # -----------------------------------------------------------------
    def run(self):
        """Run the non‑blocking keyboard loop while the timer publishes."""
        self.display()
        try:
            # Put terminal into raw mode so we can capture single keys
            tty.setraw(sys.stdin.fileno())

            while rclpy.ok():
                # Non‑blocking read – returns immediately if no key
                if select.select([sys.stdin], [], [], 0)[0]:
                    key = sys.stdin.read(1)
                    if key:
                        self.process_key(key)
                        self.update_display()

                # Spin once to let the timer callback fire
                rclpy.spin_once(self, timeout_sec=0.01)

        finally:
            # Restore the terminal to its original state
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, self.settings)
            self.stop_robot()
            sys.stdout.write('\n')
            sys.stdout.flush()


# ====================================================
#  MAIN
# ====================================================

def main(args=None):
    rclpy.init(args=args)
    node = AMRTeleop()
    try:
        node.run()
    except KeyboardInterrupt:
        pass
    finally:
        node.stop_robot()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
