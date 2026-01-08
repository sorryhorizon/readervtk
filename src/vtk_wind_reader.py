#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VTK风场垂直层可视化脚本

功能：
1. 读取VTK文件中的风场数据（U和V分量）
2. 从50米开始每5米一层，一直到150米
3. 生成每个高度层的风场可视化图片

使用方法：
python -m vtk-wind-reader input.vtk [output_dir]
python -m vtk-wind-reader --test [output_dir]  # 使用模拟数据进行测试
"""

import os
import sys
import argparse
import numpy as np
import pyvista as pv

# 获取脚本目录
src_dir = os.path.dirname(os.path.abspath(__file__))
# 获取项目根目录
project_root = os.path.dirname(src_dir)
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='VTK风场垂直层可视化脚本')
    parser.add_argument('input_file', nargs='?', help='输入VTK文件路径')
    parser.add_argument('output_dir', nargs='?', default='./output', help='输出图片目录，默认为./output')
    parser.add_argument('--test', action='store_true', help='使用模拟数据进行测试')
    parser.add_argument('--stl-dir', help='STL文件所在目录，默认为VTK文件所在目录的上级目录下的proj_temp文件夹', 
                        default=None)
    parser.add_argument('--arrow-density', type=int, default=400, help='风场箭头数量，默认为400')
    parser.add_argument('--resolution', type=str, default='1920x1080', help='输出图片分辨率，默认为1920x1080')
    return parser.parse_args()


def create_output_dir(output_dir):
    """创建输出目录"""
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)


def create_output_subdirs(output_dir, vtk_filename):
    """创建输出子目录结构"""
    # 以VTK文件名命名的子目录
    vtk_output_dir = os.path.join(output_dir, os.path.splitext(os.path.basename(vtk_filename))[0])
    
    # 2D和3D子目录
    output_dir_2d = os.path.join(vtk_output_dir, '2d')
    output_dir_3d = os.path.join(vtk_output_dir, '3d')
    
    # 创建目录
    for dir_path in [vtk_output_dir, output_dir_2d, output_dir_3d]:
        if not os.path.exists(dir_path):
            os.makedirs(dir_path)
    
    return vtk_output_dir, output_dir_2d, output_dir_3d


def generate_test_mesh():
    """生成测试用的模拟VTK网格数据或读取真实测试文件"""
    # 测试文件路径（相对路径）
    test_file = os.path.join(project_root, "example/RESULT/uvwrho-huangpu_20251010120000.vtk")
    
    # 检查测试文件是否存在
    if os.path.exists(test_file):
        print(f"使用真实测试文件: {test_file}")
        try:
            # 读取真实测试文件
            mesh = pv.read(test_file)
            return mesh
        except Exception as e:
            print(f"读取测试文件失败: {e}")
            print("将生成模拟数据...")
    else:
        print(f"测试文件不存在: {test_file}")
        print("将生成模拟数据...")
    
    # 如果测试文件不存在或读取失败，生成模拟数据
    # 创建一个3D网格
    nx, ny, nz = 50, 50, 21
    x = np.linspace(0, 100, nx)
    y = np.linspace(0, 100, ny)
    z = np.linspace(50, 150, nz)  # 从50米到150米，每5米一层
    
    # 创建坐标网格
    X, Y, Z = np.meshgrid(x, y, z, indexing='ij')
    
    # 将坐标转换为点数组
    points = np.column_stack((X.ravel(), Y.ravel(), Z.ravel()))
    
    # 创建非结构化网格
    grid = pv.UnstructuredGrid()
    grid.points = points
    
    # 生成模拟的风场数据（U, V, W分量）
    u = np.sin(points[:, 0]/10) * 5
    v = np.cos(points[:, 1]/10) * 5
    w = np.zeros_like(u)  # W分量设为0
    
    # 将风场数据添加到网格中
    wind_data = np.column_stack((u, v, w))
    grid.point_data['data'] = wind_data
    
    return grid


def read_vtk_file(input_file):
    """读取VTK文件"""
    try:
        mesh = pv.read(input_file)
        return mesh
    except Exception as e:
        print(f"读取VTK文件失败：{e}")
        sys.exit(1)


def read_stl_files(stl_dir):
    """读取指定目录下的所有STL文件"""
    stl_meshes = []
    try:
        # 遍历目录下的所有文件
        for filename in os.listdir(stl_dir):
            if filename.endswith('.stl'):
                stl_file = os.path.join(stl_dir, filename)
                # 读取STL文件
                mesh = pv.read(stl_file)
                stl_meshes.append(mesh)
                print(f"已读取STL文件：{filename}")
        return stl_meshes
    except Exception as e:
        print(f"读取STL文件失败：{e}")
        sys.exit(1)


def get_wind_data(mesh):
    """获取风场数据"""
    # 从'data'字段中提取风场分量（U, V, W）
    if 'data' not in mesh.point_data:
        print("VTK文件中未找到风场数据'data'")
        print(f"可用的数据字段：{list(mesh.point_data.keys())}")
        sys.exit(1)
    
    # data字段包含U、V、W三个分量
    wind_data = mesh.point_data['data']
    u = wind_data[:, 0]  # 第一个分量是U
    v = wind_data[:, 1]  # 第二个分量是V
    return u, v


def get_vertical_levels(mesh):
    """获取垂直层信息"""
    # 获取点坐标
    points = mesh.points
    z_coords = points[:, 2]
    
    # 计算唯一的高度值
    unique_heights = np.unique(z_coords)
    unique_heights.sort()
    
    return unique_heights


def extract_level_data(mesh, u, v, target_height):
    """提取指定高度层的数据"""
    # 获取点坐标
    points = mesh.points
    x_coords = points[:, 0]
    y_coords = points[:, 1]
    z_coords = points[:, 2]
    
    # 找到最接近目标高度的点（容差5米）
    z_diff = np.abs(z_coords - target_height)
    min_diff = np.min(z_diff)
    # 找到与目标高度最接近的所有点
    level_mask = z_diff == min_diff
    
    if not np.any(level_mask):
        return None, None, None, None
    
    # 提取该高度层的数据
    level_x = x_coords[level_mask]
    level_y = y_coords[level_mask]
    level_u = u[level_mask]
    level_v = v[level_mask]
    
    return level_x, level_y, level_u, level_v


def create_grid(level_x, level_y, level_u, level_v):
    """创建规则网格用于绘图"""
    # 获取网格的行列数
    unique_x = np.unique(level_x)
    unique_y = np.unique(level_y)
    nx = len(unique_x)
    ny = len(unique_y)
    
    # 检查网格大小是否至少为2x2
    if nx < 2 or ny < 2:
        print(f"警告：网格太小，无法生成有效图像，尺寸：{nx}x{ny}")
        return None, None, None, None
    
    # 检查数据点数量是否符合预期
    if nx * ny != len(level_x):
        # 如果不符合预期，尝试使用最近邻插值重新网格化
        from scipy.interpolate import griddata
        
        # 创建规则网格
        X, Y = np.meshgrid(unique_x, unique_y)
        
        # 插值U和V分量
        grid_u = griddata((level_x, level_y), level_u, (X, Y),
                        method='nearest')
        grid_v = griddata((level_x, level_y), level_v, (X, Y),
                        method='nearest')
    else:
        # 重塑数据为网格形式
        grid_u = level_u.reshape(ny, nx)
        grid_v = level_v.reshape(ny, nx)
        
        # 创建网格坐标
        X, Y = np.meshgrid(unique_x, unique_y)
    
    return X, Y, grid_u, grid_v


def plot_2d_wind_field(mesh, u, v, height, output_path,
                     resolution=(1920, 1080)):
    """使用matplotlib绘制2D风场图"""
    # 提取指定高度层的数据
    level_x, level_y, level_u, level_v = extract_level_data(mesh, u, v, height)
    
    if level_x is None:
        print(f"警告：高度 {height} 米处无法生成有效2D切片，跳过该高度层")
        return
    
    # 创建规则网格用于绘图
    X, Y, grid_u, grid_v = create_grid(level_x, level_y, level_u, level_v)
    
    if X is None:
        print(f"警告：高度 {height} 米处无法创建2D网格，跳过该高度层")
        return
    
    # 计算风速大小
    wind_speed = np.sqrt(grid_u**2 + grid_v**2)
    
    # 设置分辨率
    width, height_fig = resolution
    dpi = 100
    fig_width = width / dpi
    fig_height = height_fig / dpi
    
    # 创建绘图
    fig, ax = plt.subplots(figsize=(fig_width, fig_height), dpi=dpi)
    
    # 绘制风速等值线
    speed_contour = ax.contourf(X, Y, wind_speed, cmap='jet', levels=20)
    
    # 添加颜色条
    fig.colorbar(speed_contour, ax=ax, label='风速 (m/s)')
    
    # 计算箭头间隔，控制箭头密度
    skip = max(1, int(len(X) / 20))  # 每20个点绘制一个箭头
    
    # 绘制风矢量箭头
    ax.quiver(X[::skip, ::skip], Y[::skip, ::skip], 
              grid_u[::skip, ::skip], grid_v[::skip, ::skip], 
              color='black', scale=50, width=0.002)
    
    # 设置标题和坐标轴
    ax.set_title(f'2D风场可视化 - 高度: {height}米', fontsize=16)
    ax.set_xlabel('X坐标')
    ax.set_ylabel('Y坐标')
    
    # 设置坐标轴刻度
    ax.tick_params(axis='both', which='major', labelsize=12)
    
    # 保存图片
    plt.tight_layout()
    plt.savefig(output_path, dpi=dpi, bbox_inches='tight')
    plt.close(fig)
    
    print(f"已生成2D图片: {output_path}")


def plot_wind_field(mesh, u, v, height, output_path, stl_meshes,
                  arrow_density=400, resolution=(1920, 1080)):
    """使用pyvista绘制3D风场并叠加STL模型，实现类似Paraview的效果"""
    # 创建Plotter对象，提高分辨率
    plotter = pv.Plotter(off_screen=True, window_size=resolution)
    
    # 计算风速大小
    wind_speed = np.sqrt(u**2 + v**2)
    
    # 将风速数据添加到mesh
    mesh.point_data['wind_speed'] = wind_speed
    
    # 创建风场切片（在指定高度）
    slice_mesh = mesh.slice(normal='z', origin=(0, 0, height))
    
    # 检查切片是否为空
    if slice_mesh.n_points == 0:
        print(f"警告：高度 {height} 米处无法生成有效3D切片，跳过该高度层")
        return
    
    # 添加STL模型到场景（类似Paraview效果：白色建筑）
    for stl_mesh in stl_meshes:
        # 使用白色，高不透明度，添加黑色边缘高亮
        plotter.add_mesh(stl_mesh, color='white', opacity=1.0, 
                       edge_color='black', line_width=0.3)
    
    # 添加风场切片到场景（类似Paraview效果：红蓝渐变，低透明度）
    # 使用'jet' colormap，从蓝到红的渐变
    # 设置show_scalar_bar=False，避免自动添加颜色条
    plotter.add_mesh(slice_mesh, scalars='wind_speed', cmap='jet', opacity=0.7, show_scalar_bar=False)
    # 手动添加一个颜色条
    plotter.add_scalar_bar(title='风速 (m/s)', vertical=True)
    
    # 添加风矢量（根据箭头密度自动调整间隔）
    # 提取切片上的点和矢量数据
    slice_points = slice_mesh.points
    slice_wind_data = slice_mesh.point_data['data']
    
    # 计算箭头间隔，目标约为arrow_density个箭头
    total_points = len(slice_points)
    skip = max(1, int(total_points / arrow_density))
    
    # 确保至少有一些箭头
    if skip > total_points:
        skip = total_points // 10
    
    # 绘制风矢量，优化箭头效果：增大箭头大小，提高透明度，使用更明显的颜色
    plotter.add_arrows(slice_points[::skip], slice_wind_data[::skip], 
                      mag=30, color='black', opacity=0.9, line_width=2)
    
    # 设置相机位置和角度（保持原有设置）
    plotter.camera_position = 'xy'  # 从顶部俯视
    plotter.reset_camera()  # 重置相机以适应所有对象
    plotter.camera.zoom(1.1)  # 稍微放大
    
    # 设置标题
    plotter.add_title(f'3D风场可视化 - 高度: {height}米', font_size=16)
    
    # 保存图片
    plotter.screenshot(output_path)
    plotter.close()
    
    print(f"已生成3D图片: {output_path}")


def main():
    """主函数"""
    # 解析命令行参数
    args = parse_args()
    input_file = args.input_file
    output_dir = args.output_dir
    stl_dir = args.stl_dir
    arrow_density = args.arrow_density
    test_mode = args.test
    
    # 检查参数
    if not test_mode and not input_file:
        print("错误：请指定输入VTK文件路径或使用--test参数")
        print("使用方法：python -m vtk-wind-reader input.vtk [output_dir]")
        print("或：python -m vtk-wind-reader --test [output_dir]")
        sys.exit(1)
    
    # 解析分辨率参数
    try:
        width, height = map(int, args.resolution.split('x'))
        resolution = (width, height)
    except ValueError:
        print(f"无效的分辨率格式: {args.resolution}")
        print("使用默认分辨率: 1920x1080")
        resolution = (1920, 1080)
    
    # 测试模式
    if test_mode:
        print("使用测试模式，生成模拟数据...")
        mesh = generate_test_mesh()
        # 加载测试用的STL地形文件（相对路径）
        stl_file = os.path.join(project_root, "example/proj_temp/huangpu_DEM.stl")
        if os.path.exists(stl_file):
            try:
                stl_meshes = [pv.read(stl_file)]
                print(f"已加载测试STL文件: {stl_file}")
            except Exception as e:
                print(f"读取测试STL文件失败: {e}")
                stl_meshes = []
        else:
            print(f"测试STL文件不存在: {stl_file}")
            stl_meshes = []
        vtk_filename = "test"
        
        # 创建输出子目录
        vtk_output_dir, output_dir_2d, output_dir_3d = create_output_subdirs(output_dir, vtk_filename)
        print(f"输出目录：")
        print(f"  - 2D风场图：{output_dir_2d}")
        print(f"  - 3D风场图：{output_dir_3d}")
    else:
        # 设置默认STL目录
        if stl_dir is None:
            # 获取VTK文件所在目录
            vtk_dir = os.path.dirname(input_file)
            # 获取上级目录
            parent_dir = os.path.dirname(vtk_dir)
            # 构建默认STL目录路径
            stl_dir = os.path.join(parent_dir, 'proj_temp')
        
        # 读取VTK文件
        mesh = read_vtk_file(input_file)
        
        # 尝试读取STL文件
        try:
            stl_meshes = read_stl_files(stl_dir)
        except Exception as e:
            print(f"读取STL文件失败：{e}")
            print("将跳过STL模型加载，只生成风场图")
            stl_meshes = []
        
        # 创建输出子目录
        vtk_filename = input_file
        vtk_output_dir, output_dir_2d, output_dir_3d = create_output_subdirs(output_dir, vtk_filename)
        print(f"输出目录：")
        print(f"  - 2D风场图：{output_dir_2d}")
        print(f"  - 3D风场图：{output_dir_3d}")
    
    # 获取风场数据
    u, v = get_wind_data(mesh)
    
    # 定义垂直层范围
    start_height = 50
    end_height = 150
    step = 5
    heights = np.arange(start_height, end_height + step, step)
    
    # 处理每个高度层
    for height in heights:
        # 生成2D图片文件名
        output_file_2d = os.path.join(output_dir_2d, f'wind_field_2d_{height}m.png')
        # 生成3D图片文件名
        output_file_3d = os.path.join(output_dir_3d, f'wind_field_3d_{height}m.png')
        
        # 绘制2D风场并保存图片
        plot_2d_wind_field(mesh, u, v, height, output_file_2d, resolution=resolution)
        
        # 绘制3D风场并保存图片
        plot_wind_field(mesh, u, v, height, output_file_3d, stl_meshes, 
                       arrow_density=arrow_density, resolution=resolution)
    
    print(f"所有图片已生成，保存在：{output_dir}")


if __name__ == "__main__":
    main()
