#!/bin/bash
cat > /tmp/filter_demo.py <<'PY'
import math, sys

FS = 100.0

def notch(f0, q):
    w = 2 * math.pi * f0 / FS
    a = math.sin(w) / (2 * q)
    c = math.cos(w)
    b0, b1, b2 = 1, -2 * c, 1
    a0, a1, a2 = 1 + a, -2 * c, 1 - a
    s = None
    def step(x):
        nonlocal s
        if s is None:
            s = [x, x, x, x]
        x1, x2, y1, y2 = s
        y = (b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2) / a0
        s = [x, x1, y, y1]
        return y
    return step

def intended(t):
    return 0.9 + 0.3 * math.sin(2 * math.pi * 0.2 * t), -1.1 + 0.4 * math.sin(2 * math.pi * 0.2 * t + 1)

def tremor(t):
    ph = 2 * math.pi * 8.5 * t + 3 * math.sin(2 * math.pi * 0.3 * t)
    return 0.04 * math.sin(ph), 0.04 * math.sin(ph + 1.5)

def tip(q2, q3):
    return (0.15 * math.cos(q2) + 0.12 * math.cos(q2 + q3),
            0.11 + 0.15 * math.sin(q2) + 0.12 * math.sin(q2 + q3))

filters = [notch(8.5, 1.5), notch(8.5, 1.5)]

def sample(t):
    want = intended(t)
    raw = [a + b for a, b in zip(want, tremor(t))]
    out = [f(x) for f, x in zip(filters, raw)]
    return want, raw, out

def report():
    er, ef = [], []
    for i in range(3000):
        want, raw, out = sample(i / FS)
        if i >= 200:
            er.append(math.dist(tip(*raw), tip(*want)))
            ef.append(math.dist(tip(*out), tip(*want)))
    rms = lambda e: 1000 * math.sqrt(sum(v * v for v in e) / len(e))
    print(f"Tip error RMS  raw: {rms(er):.1f} mm   filtered: {rms(ef):.1f} mm")

def ros():
    import rclpy
    from sensor_msgs.msg import JointState
    from nav_msgs.msg import Path
    from geometry_msgs.msg import PoseStamped
    rclpy.init()
    node = rclpy.create_node('filter_demo')
    arms = {}
    for name, y in (('raw', 0.12), ('filt', -0.12)):
        path = Path()
        path.header.frame_id = 'world'
        arms[name] = (node.create_publisher(JointState, f'/{name}/joint_states', 10),
                      node.create_publisher(Path, f'/{name}/trail', 10), path, y)
    n = 0
    def tick():
        nonlocal n
        _, raw, out = sample(n / FS)
        n += 1
        for name, q in (('raw', raw), ('filt', out)):
            joints, trail, path, y = arms[name]
            m = JointState()
            m.header.stamp = node.get_clock().now().to_msg()
            m.name = ['base_rotate', 'shoulder_lift', 'elbow', 'jaw_left_joint', 'jaw_right_joint']
            m.position = [0.0, q[0], q[1], 0.15, 0.15]
            joints.publish(m)
            p = PoseStamped()
            p.header.frame_id = 'world'
            x, z = tip(*q)
            p.pose.position.x, p.pose.position.y, p.pose.position.z = x, y + 0.023, z
            path.poses = (path.poses + [p])[-300:]
            if n % 5 == 0:
                trail.publish(path)
    node.create_timer(1 / FS, tick)
    rclpy.spin(node)

if '--report' in sys.argv:
    report()
else:
    ros()
PY

python3 /tmp/filter_demo.py --report
source /opt/ros/jazzy/setup.bash

{
  echo "Visualization Manager:"
  echo "  Global Options:"
  echo "    Fixed Frame: world"
  echo "  Displays:"
  echo "    - {Class: rviz_default_plugins/Grid, Name: Grid, Enabled: true, Cell Size: 0.05}"
  for n in raw filt; do
    [ $n = raw ] && col="255; 60; 60" || col="60; 255; 60"
    echo "    - {Class: rviz_default_plugins/RobotModel, Name: $n, Enabled: true, TF Prefix: $n, Description Topic: {Value: /$n/robot_description, Durability Policy: Transient Local}}"
    echo "    - {Class: rviz_default_plugins/Path, Name: ${n}_trail, Enabled: true, Color: $col, Topic: {Value: /$n/trail}}"
  done
  echo "  Views:"
  echo "    Current: {Class: rviz_default_plugins/Orbit, Distance: 0.9, Yaw: 1.57, Pitch: 0.25, Focal Point: {X: 0.1, Y: 0, Z: 0.15}}"
} > /tmp/filter.rviz

trap 'kill 0' EXIT
for n in raw filt; do
  [ $n = raw ] && y=0.12 || y=-0.12
  ros2 run robot_state_publisher robot_state_publisher --ros-args -r __ns:=/$n -p frame_prefix:=$n/ -p robot_description:="$(cat $HOME/surgical_arm.urdf)" &
  ros2 run tf2_ros static_transform_publisher --y $y --frame-id world --child-frame-id $n/base_link &
done
python3 /tmp/filter_demo.py &
rviz2 -d /tmp/filter.rviz
