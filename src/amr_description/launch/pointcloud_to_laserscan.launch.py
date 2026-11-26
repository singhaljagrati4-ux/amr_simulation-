from launch import LaunchDescription
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterFile
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():

    config_file = os.path.join(
        get_package_share_directory('amr_description'),
        'config',
        'pointcloud_to_laserscan.yaml'
    )

    return LaunchDescription([
        Node(
            package='pointcloud_to_laserscan',
            executable='pointcloud_to_laserscan_node',
            name='pointcloud_to_laserscan',
            output='screen',
            parameters=[
                config_file,
                {'use_sim_time': True}
            ],
            remappings=[
                ('cloud_in', '/livox/points/points'),
                ('scan', '/scan')
            ]
        )
    ])
