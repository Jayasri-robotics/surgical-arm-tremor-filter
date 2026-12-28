#!/bin/bash
source /opt/ros/jazzy/setup.bash

cat > /tmp/arm_view.rviz <<'CFG'
Visualization Manager:
  Global Options:
    Fixed Frame: base_link
  Displays:
    - Class: rviz_default_plugins/Grid
      Name: Grid
      Enabled: true
      Cell Size: 0.05
    - Class: rviz_default_plugins/RobotModel
      Name: RobotModel
      Enabled: true
      Description Topic:
        Value: /robot_description
  Tools:
    - Class: rviz_default_plugins/MoveCamera
  Views:
    Current:
      Class: rviz_default_plugins/Orbit
      Distance: 0.8
      Yaw: 1.57
      Pitch: 0.35
      Focal Point: {X: 0.1, Y: 0, Z: 0.15}
CFG

cat > /tmp/arm_move.py <<'PY'
import math, rclpy
from sensor_msgs.msg import JointState

rclpy.init()
node = rclpy.create_node('arm_move')
pub = node.create_publisher(JointState, 'joint_states', 10)
t = 0.0

def tick():
    global t
    t += 1 / 30
    s = math.sin(t)
    jaw = 0.25 + 0.2 * math.sin(3 * t)
    m = JointState()
    m.header.stamp = node.get_clock().now().to_msg()
    m.name = ['base_rotate', 'shoulder_lift', 'elbow', 'jaw_left_joint', 'jaw_right_joint']
    m.position = [0.6 * math.sin(0.5 * t), 1.0 + 0.3 * s, -1.2 + 0.4 * s, jaw, jaw]
    pub.publish(m)

node.create_timer(1 / 30, tick)
rclpy.spin(node)
PY

trap 'kill 0' EXIT
ros2 run robot_state_publisher robot_state_publisher --ros-args -p robot_description:="$(cat $HOME/surgical_arm.urdf)" &
python3 /tmp/arm_move.py &
rviz2 -d /tmp/arm_view.rviz
