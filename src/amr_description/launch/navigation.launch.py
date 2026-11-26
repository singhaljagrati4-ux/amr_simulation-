from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():

    pkg_share = get_package_share_directory('amr_description')
    nav2_params_file = os.path.join(pkg_share, 'config', 'nav2_params.yaml')

    # ── Map server — loads the saved map file ─────────────────────────────────
    map_server = Node(
        package='nav2_map_server',
        executable='map_server',
        name='map_server',
        output='screen',
        parameters=[
            nav2_params_file,
            {'use_sim_time': True}
        ]
    )

    # ── AMCL — localises robot on the saved map (publishes map→odom TF) ───────
    amcl = Node(
        package='nav2_amcl',
        executable='amcl',
        name='amcl',
        output='screen',
        parameters=[
            nav2_params_file,
            {'use_sim_time': True}
        ]
    )

    # ── Controller server — follows the planned path ───────────────────────────
    controller_server = Node(
        package='nav2_controller',
        executable='controller_server',
        name='controller_server',
        output='screen',
        parameters=[
            nav2_params_file,
            {'use_sim_time': True}
        ],
        remappings=[
            # TwistStamped output → diff_drive_controller
            ('cmd_vel', '/diff_drive_controller/cmd_vel'),
        ]
    )

    # ── Planner server — computes shortest path on the global costmap ──────────
    planner_server = Node(
        package='nav2_planner',
        executable='planner_server',
        name='planner_server',
        output='screen',
        parameters=[
            nav2_params_file,
            {'use_sim_time': True}
        ]
    )

    # ── Smoother server ────────────────────────────────────────────────────────
    smoother_server = Node(
        package='nav2_smoother',
        executable='smoother_server',
        name='smoother_server',
        output='screen',
        parameters=[
            nav2_params_file,
            {'use_sim_time': True}
        ]
    )

    # ── Behavior server — recovery behaviors (spin, backup, wait) ─────────────
    behavior_server = Node(
        package='nav2_behaviors',
        executable='behavior_server',
        name='behavior_server',
        output='screen',
        parameters=[
            nav2_params_file,
            {'use_sim_time': True}
        ],
        remappings=[
            ('cmd_vel', '/diff_drive_controller/cmd_vel'),
        ]
    )

    # ── BT Navigator — high-level goal execution via behaviour trees ───────────
    bt_navigator = Node(
        package='nav2_bt_navigator',
        executable='bt_navigator',
        name='bt_navigator',
        output='screen',
        parameters=[
            nav2_params_file,
            {'use_sim_time': True}
        ]
    )

    # ── Waypoint follower ──────────────────────────────────────────────────────
    waypoint_follower = Node(
        package='nav2_waypoint_follower',
        executable='waypoint_follower',
        name='waypoint_follower',
        output='screen',
        parameters=[
            nav2_params_file,
            {'use_sim_time': True}
        ]
    )

    # ── Lifecycle manager — configure + activate all Nav2 nodes ───────────────
    lifecycle_manager_nav = Node(
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name='lifecycle_manager_navigation',
        output='screen',
        parameters=[{
            'use_sim_time': True,
            'autostart': True,
            'node_names': [
                'map_server',
                'amcl',
                'controller_server',
                'smoother_server',
                'planner_server',
                'behavior_server',
                'bt_navigator',
                'waypoint_follower',
            ]
        }]
    )

    return LaunchDescription([
        map_server,
        amcl,
        controller_server,
        planner_server,
        smoother_server,
        behavior_server,
        bt_navigator,
        waypoint_follower,
        lifecycle_manager_nav,
    ])
