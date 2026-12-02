import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def _launch_map_server(context, *args, **kwargs):
    pkg_share = get_package_share_directory('amr_description')
    nav2_params_file = os.path.join(pkg_share, 'config', 'nav2_params.yaml')

    map_arg = LaunchConfiguration('map').perform(context).strip()
    if os.path.isabs(map_arg) or os.path.exists(map_arg):
        map_yaml_path = os.path.abspath(map_arg)
    else:
        map_yaml_path = os.path.join(pkg_share, 'maps', map_arg)

    if not os.path.isfile(map_yaml_path):
        raise FileNotFoundError(
            f"Map file not found: '{map_yaml_path}'. "
            f"Pass a valid path or filename in {os.path.join(pkg_share, 'maps')} "
            'via map:=<file.yaml>.'
        )

    map_server = Node(
        package='nav2_map_server',
        executable='map_server',
        name='map_server',
        output='screen',
        parameters=[
            nav2_params_file,
            {
                'use_sim_time': True,
                'yaml_filename': map_yaml_path,
            },
        ],
    )

    lifecycle_manager_map = Node(
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name='lifecycle_manager_map',
        output='screen',
        parameters=[{
            'use_sim_time': True,
            'autostart': True,
            'node_names': ['map_server'],
        }],
    )

    return [map_server, lifecycle_manager_map]


def generate_launch_description():
    pkg_share = get_package_share_directory('amr_description')
    default_map = os.path.join(pkg_share, 'maps', 'my_map.yaml')

    return LaunchDescription([
        DeclareLaunchArgument(
            'map',
            default_value=default_map,
            description=(
                'Full path to the map .yaml file, or a filename inside '
                'amr_description/maps/ (e.g. map:=amr_world.yaml).'
            ),
        ),
        OpaqueFunction(function=_launch_map_server),
    ])
