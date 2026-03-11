from setuptools import setup

package_name = 'R1Pro_core'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='R1Pro User',
    maintainer_email='user@example.com',
    description='Encapsulation framework for Galaxea R1 Pro (ROS 2)',
    license='BSD',
    tests_require=['pytest'],
    entry_points={},
)
