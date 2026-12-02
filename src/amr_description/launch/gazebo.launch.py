from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    RegisterEventHandler,
    TimerAction,
)
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():

    pkg_share = FindPackageShare('amr_description')

    world_file = PathJoinSubstitution([pkg_share, 'amr_world.sdf'])
    default_rviz_config = PathJoinSubstitution([pkg_share, 'rviz', 'amr_sim.rviz'])

    rviz_config_arg = DeclareLaunchArgument(
        'rviz_config',
        default_value=default_rviz_config,
        description='Path to the RViz2 configuration file.'
    )

    xacro_file = PathJoinSubstitution([
        pkg_share,
        'urdf',
        'amr.urdf.xacro'
    ])

    robot_description = {
        'robot_description': ParameterValue(
            Command(['xacro ', xacro_file]),
            value_type=str
        )
    }

    # Gazebo simulation clock bridge
    clock_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='clock_bridge',
        arguments=[
            '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock'
        ],
        parameters=[{'use_sim_time': True}],
        output='screen'
    )

    # Livox Mid-360 point cloud bridge
    livox_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='livox_bridge',
        arguments=[
            '/livox/points/points@sensor_msgs/msg/PointCloud2[gz.msgs.PointCloudPacked'
        ],
        parameters=[{'use_sim_time': True}],
        output='screen'
    )

    # Start Gazebo Sim
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([
                FindPackageShare('ros_gz_sim'),
                'launch',
                'gz_sim.launch.py'
            ])
        ),
        launch_arguments={
            'gz_args': ['-r ', world_file]
        }.items()
    )

    # Publish robot description and TF
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[
            robot_description,
            {'use_sim_time': True}
        ],
        output='screen'
    )

    # Spawn AMR into Gazebo
    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-topic', 'robot_description',
            '-name', 'industrial_amr',
            '-z', '0.1007'
        ],
        output='screen'
    )

    # Spawn joint state broadcaster
    spawn_joint_state_broadcaster = Node(
        package='controller_manager',
        executable='spawner',
        arguments=[
            'joint_state_broadcaster',
            '--controller-manager',
            '/controller_manager'
        ],
        output='screen'
    )

    # Spawn diff drive controller (controls 4-wheel skid-steer)
    spawn_diff_drive_controller = Node(
        package='controller_manager',
        executable='spawner',
        arguments=[
            'diff_drive_controller',
            '--controller-manager',
            '/controller_manager'
        ],
        output='screen'
    )

    # Start joint state broadcaster after robot is spawned
    start_joint_state_broadcaster = RegisterEventHandler(
        OnProcessExit(
            target_action=spawn_robot,
            on_exit=[
                spawn_joint_state_broadcaster
            ]
        )
    )

    # Start diff drive controller after joint state broadcaster
    start_diff_drive_controller = RegisterEventHandler(
        OnProcessExit(
            target_action=spawn_joint_state_broadcaster,
            on_exit=[
                spawn_diff_drive_controller
            ]
        )
    )

    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz',
        output='screen',
        arguments=['-d', LaunchConfiguration('rviz_config')],
        parameters=[{
            'use_sim_time': True
        }]
    )

    return LaunchDescription([
        rviz_config_arg,
        gazebo,
        clock_bridge,
        livox_bridge,
        robot_state_publisher,
        rviz_node,

        TimerAction(
            period=5.0,
            actions=[spawn_robot]
        ),

        start_joint_state_broadcaster,
        start_diff_drive_controller,
    ])
