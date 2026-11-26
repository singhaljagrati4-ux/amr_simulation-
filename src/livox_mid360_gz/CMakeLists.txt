cmake_minimum_required(VERSION 3.16)

project(livox_mid360_gz)

find_package(ament_cmake REQUIRED)
find_package(gz-sim8 REQUIRED)
find_package(gz-transport13 REQUIRED)
find_package(gz-msgs10 REQUIRED)

add_library(livox_mid360_plugin SHARED
  src/livox_mid360_plugin.cpp
)

target_compile_features(livox_mid360_plugin
  PUBLIC cxx_std_17
)

target_link_libraries(livox_mid360_plugin
  PRIVATE
    gz-sim8::gz-sim8
    gz-transport13::gz-transport13
    gz-msgs10::gz-msgs10
)

install(
  TARGETS livox_mid360_plugin
  LIBRARY DESTINATION lib
)

ament_package()
