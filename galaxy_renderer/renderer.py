from astropy.visualization import make_lupton_rgb
from typing import Iterator, Any
from .config import star_classes
from mpl_toolkits import mplot3d
import matplotlib.pyplot as plt
import matplotlib.colors as col
from termcolor import colored
import star_catalogues as sc
from pathlib import Path
import matplotlib as mpl
import pandas as pd
import numpy as np
import datetime
import pprint
import random
import time
import json
import copy


def render_frames(
        preset: str,
        
        frames: int,
        resolution: list[int],
        output_dir: str,

        camera_pos,
        camera_roll,
        camera_pitch,
        camera_yaw,
        fov,

        twinkle: float,
        brightness_mult: float,
        
        data_files: str,
        get_stars_per_file: int,
        star_data_output_dir: str,
        csv_files_per_output_file: int,
        
        galactic_center: list[float],
        max_distance: float,

        irrelative_vel,
        absolute_vel: bool
    ):

    start_time = time.time()

    print(colored('\n  READING STAR CATALOGUES', 'magenta'))
    
    star_files: list[Path] = sc.star_data(
        glob_str=data_files,
        get_stars_per_file=get_stars_per_file,
        out_dir=star_data_output_dir,
        csv_files_per_output_file=csv_files_per_output_file,
        origin=galactic_center,
        max_distance=max_distance
    )
    n_files: int = len(star_files)
    
    end_time = time.time()
    print(colored(f'    Got {n_files} files in {datetime.timedelta(seconds=end_time - start_time)}', 'green'))
    # plot_3d(star_files, cmap='viridis')

    start_time = time.time()

    print(colored('\n  RENDERING FRAMES', 'magenta'))

    progress: list[int] = []
    
    cam_pos: list[float] = [0.0, 0.0, 0.0]    
    cam_r: float = 0.0
    cam_p: float = 0.0
    cam_y: float = 0.0
    cam_pt: float = 0.0
    cam_yt: float = 0.0
    
    star_pos: list[float] = [0.0, 0.0, 0.0]
    star_distance: float = 0.0

    cam_look_vec: list[float] = [0.0, 0.0, 0.0]
    cam_look_vec_outer: list[float] = [0.0, 0.0, 0.0]
    cam_look_vecs: list[list[list[float]]] = []
    cam_look_vecs_search: dict = {}
    diff_vec: list[float] = [0.0, 0.0, 0.0]
    ir_diff_vec: list[float] = [0.0, 0.0, 0.0]
    ir_distance: float = 0.0

    search_factors: list[list[int]] = [prime_factors(n) for n in resolution]
    n_factors: int = max([len(sf) for sf in search_factors])
    search_factors = [[1]*(n_factors - len(sf)) + sf for sf in search_factors]
    # search_factors = [[f * int(np.prod(sf[:i])) for i, f in enumerate(sf)] for sf in search_factors]
    
    found_intersection: bool = False

    image: list[list[list[float]]] = []
    stars: dict[str, Any] = {}
    for frame in range(frames):
        print(f'    {str(frame+1).rjust(len(str(frames)))}/{frames} - Rendering frame {frame+1}')
        frame_start_time = time.time()
        
        cam_pos = camera_pos(frame)
        cam_r = camera_roll(frame)
        cam_p = camera_pitch(frame)
        cam_y = camera_yaw(frame)

        cam_look_vec = look_vec(cam_r, cam_p, cam_y)
        cam_look_vecs = [[[0.0 for _ in range(3)] for _ in range(resolution[0])] for _ in range(resolution[1])]

        cam_yt = cam_y + (fov(frame) * 0.5)
        cam_pt = cam_p - (fov(frame) * (resolution[1] / resolution[0]) * 0.5)
        cam_look_vec_outer = look_vec(cam_r, cam_pt, cam_yt)

        for c in range(resolution[0]):
            for r in range(resolution[1]):
                # TODO: fix fisheye here
                # probably very hard due to p-ary search thingy
                
                cam_pt = cam_p - (fov(frame) * ((r / (resolution[1])) - 0.5 + (0.5 / resolution[1])) * resolution[1] / resolution[0])
                cam_yt = cam_y + (fov(frame) * ((c / (resolution[0])) - 0.5 + (0.5 / resolution[0])))
                
                cam_look_vecs[r][c] = look_vec(cam_r, cam_pt, cam_yt)

        pixel_angular_diameter = fov(frame) / resolution[0]
        
        image = [[[0.0 for _ in range(3)] for _ in range(resolution[0])] for _ in range(resolution[1])]
        
        print(f'    {''.rjust(4 + 2*len(str(frames)))}Generating search tree...', end='', flush=True)
        search_tree_start_time = time.time()
        cam_look_vecs_search = create_search_tree(
                                    roll=cam_r,
                                    pitch=cam_p,
                                    yaw=cam_y,
                                    
                                    fov_horiz=fov(frame),
                                    fov_vert=fov(frame) * resolution[1]/resolution[0],
                                    
                                    search_factors=search_factors,

                                    coords=[0.0, 0.0],
                                    resolution=[1, 1]
                                )

        # boink = pprint.pformat(cam_look_vecs_search)
        # with open('boink.txt', 'w') as boinkfile:
        #     boinkfile.write(boink)
            
        search_tree_end_time = time.time()
        print(f' Done! ({datetime.timedelta(seconds=search_tree_end_time - search_tree_start_time)})')

        # figst = plt.figure()
        # axst = plt.axes(projection='3d')
        # axst.set_xlim(-1.0, 1.0)
        # axst.set_ylim(-1.0, 1.0)
        # axst.set_zlim(-1.0, 1.0)
        # axst.quiver(0.0, 0.0, 0.0, cam_look_vec_outer[0], cam_look_vec_outer[1], cam_look_vec_outer[2], color='red')
        # axst.quiver(0.0, 0.0, 0.0, cam_look_vec[0], cam_look_vec[1], cam_look_vec[2], color='green')
        
        # test_search_tree(cam_look_vecs_search, axst, 0)
        # test_look_vecs(cam_look_vecs, cam_look_vec, cam_look_vec_outer, axst)
        
        # plt.show()
        # return

        for nf, sf in enumerate(star_files):
            visible_stars_this_file = 0

            print(f'    {str(nf+1).rjust(len(str(n_files)) + 4 + 2*len(str(frames)))}/{n_files} - Reading from file {sf.name}', end='', flush=True)
            file_start_time = time.time()
            
            with open(sf, 'r') as sfr:
                stars = json.load(sfr)

            print(f' ({len(stars['stars'])} stars)')
            progress = [int(i) for i in np.linspace(0.0, len(stars['stars']), len(f'Reading from file {sf.name} ({len(stars['stars'])} stars)'))]
            
            print(f'    {''.rjust(8 + 2*len(str(frames)) + 2*len(str(n_files)))}', end='', flush=True)

            found_intersection = False
            for si, s in enumerate(stars['stars']):
                random.seed(si + len(s['name']))
                
                star_pos = [s['x'], s['y'], s['z']]
                diff_vec = [star_pos[i] - cam_pos[i] for i in range(3)]
                star_distance = np.sqrt(np.dot(diff_vec, diff_vec))

                ir_diff_vec = [diff_vec[i] + (star_distance * irrelative_vel(frame)[i]) for i in range(3)]

                if np.dot(cam_look_vec, [v / np.sqrt(np.dot(ir_diff_vec, ir_diff_vec)) for v in ir_diff_vec]) >= np.dot(cam_look_vec, cam_look_vec_outer):
                    star_color = [1.0, 1.0, 1.0] # TODO

                    if all(star_color):
                        ir_distance = np.sqrt(np.dot(ir_diff_vec, ir_diff_vec))
                        if s['radius'] < ir_distance:
                            angular_diameter = 2 * np.arcsin(s['radius'] / ir_distance)
                        else:
                            angular_diameter = np.pi

                        if angular_diameter > pixel_angular_diameter:
                            visible_stars_this_file += 1
                            
                            for c in range(resolution[0]):
                                for r in range(resolution[1]):
                                    # https://en.wikipedia.org/wiki/Line%E2%80%93sphere_intersection#Calculation_using_vectors_in_3D
                                    
                                    vec_u = cam_look_vecs[r][c]

                                    nabla = np.dot(vec_u, ir_diff_vec)**2 - np.dot(ir_diff_vec, ir_diff_vec) + s['radius']**2
                                    if nabla >= 0:
                                        found_intersection = True
                                        image[r][c] = [sum(cs) for cs in zip(image[r][c], star_color)]
                                    
                        elif any(random.choices([False, True], cum_weights=[twinkle, 1.0])):
                            search_result = cam_look_vecs_search
                            while type(search_result) is dict:
                                closest_bucket = None
                                closest_bucket_dot = None
                                
                                for v in search_result:
                                    bucket_dot = np.dot(ir_diff_vec, list(v))

                                    if closest_bucket_dot is None or bucket_dot > closest_bucket_dot:
                                        closest_bucket_dot = bucket_dot
                                        closest_bucket = v

                                search_result = search_result[closest_bucket]

                            angle_to_closest_pixel = np.arccos(np.dot(ir_diff_vec, list(closest_bucket)) / ir_distance) # shut up type checker
                            if angle_to_closest_pixel < np.sqrt(2) * pixel_angular_diameter / 2:
                                visible_stars_this_file += 1
                            
                                closest_pixel_coords = [int(p) for p in search_result]

                                apparent_brightness = brightness_mult * s['luminosity'] / (4 * np.pi * (ir_distance**2))
                                star_color_dimmed = [apparent_brightness * comp for comp in star_color]

                                image[closest_pixel_coords[1]][closest_pixel_coords[0]] = [sum(comps) for comps in zip(image[closest_pixel_coords[1]][closest_pixel_coords[0]], star_color_dimmed)]

                if si in progress:
                    print('!' if found_intersection else '.', end='', flush=True)
                    found_intersection = False

            file_end_time = time.time()
            print(f'\n    {''.rjust(8 + 2*len(str(frames)) + 2*len(str(n_files)))}Completed pass {str(nf+1)}/{n_files} in {datetime.timedelta(seconds=file_end_time - file_start_time)} ({visible_stars_this_file} stars rendered)')
        
        out_dir_path: Path = Path(__file__).parent.parent / 'output' / output_dir
        out_dir_path.mkdir(parents=True, exist_ok=True)
        out_file_path = out_dir_path / ('image.png' if frames == 1 else f'frame{str(frame+1).zfill(len(str(frames)))}.png')
        
        frame_end_time = time.time()
        print(f'    {''.rjust(4 + 2*len(str(frames)))}Rendered frame in {datetime.timedelta(seconds=frame_end_time - frame_start_time)}')

        print(f'    {''.rjust(4 + 2*len(str(frames)))}Saving image to {out_file_path}...', end='', flush=True)
        draw_image(image, resolution, out_file_path)
        print(f' Done!')
    
    end_time = time.time()
    print(colored(f'    Rendered {frames} frame{'' if frames == 1 else 's'} in {datetime.timedelta(seconds=end_time - start_time)}', 'green')+'\n')


def look_vec(roll: float, pitch: float, yaw: float) -> list[float]:
    axis: np.ndarray = np.array([1.0, 0.0, 0.0])

    r_rad: np.float64 = np.deg2rad(roll)
    p_rad: np.float64 = np.deg2rad(pitch)
    y_rad: np.float64 = np.deg2rad(yaw)
    
    r_mat: np.ndarray = np.array([
            [ 1.0,           0.0,            0.0 ],
            [ 0.0, np.cos(r_rad), -np.sin(r_rad) ],
            [ 0.0, np.sin(r_rad),  np.cos(r_rad) ]
        ])
    p_mat: np.ndarray = np.array([
            [  np.cos(p_rad), 0.0, np.sin(p_rad) ],
            [            0.0, 1.0,           0.0 ],
            [ -np.sin(p_rad), 0.0, np.cos(p_rad) ]
        ])
    y_mat: np.ndarray = np.array([
            [ np.cos(y_rad), -np.sin(y_rad), 0.0 ],
            [ np.sin(y_rad),  np.cos(y_rad), 0.0 ],
            [           0.0,            0.0, 1.0 ]
        ])
    
    # Y * (P * (R * x))
    vec: np.ndarray = r_mat.dot(p_mat.dot(y_mat.dot(axis)))

    return list(vec)


# https://stackoverflow.com/questions/15347174/python-finding-prime-factors
def prime_factors(n):
    i = 2
    factors = []
    while i * i <= n:
        if n % i:
            i += 1
        else:
            n //= i
            factors.append(i)
    if n > 1:
        factors.append(n)
    return factors


def create_search_tree(
        roll: float,
        pitch: float,
        yaw: float,
        
        fov_horiz: float,
        fov_vert: float,
        
        search_factors: list[list[int]],

        coords: list[float],
        resolution: list[int]
    ) -> dict:

    # TODO: output coords are all screwy, fix them

    search_tree: dict = {}

    ref_fov_horiz = fov_horiz / search_factors[0][0]
    ref_fov_vert = fov_vert / search_factors[1][0]

    ref_resolution = [
        resolution[0] * search_factors[0][0],
        resolution[1] * search_factors[1][0]
    ]
    
    for i in range(search_factors[0][0]):
        for j in range(search_factors[1][0]):
            # del_pitch = -fov_horiz*((j / search_factors[1][0]) - 0.5 + (0.5 / search_factors[1][0]))
            # del_yaw = fov_vert*((i / search_factors[0][0]) - 0.5 + (0.5 / search_factors[0][0]))

            del_pitch = -(fov_vert * ((j / search_factors[1][0]) - 0.5 + (0.5 / search_factors[1][0]) ))# + (1.0 / ref_resolution[0])))
            del_yaw = (fov_horiz * ((i / search_factors[0][0]) - 0.5 + (0.5 / search_factors[0][0])))

            ref_pitch = pitch + del_pitch
            ref_yaw = yaw + del_yaw

            ref_coords = [
                coords[0] + ((i / search_factors[0][0])) * np.prod(search_factors[0]),
                coords[1] + ((j / search_factors[1][0])) * np.prod(search_factors[1])
            ]

            # cam_pt = cam_p - (fov(frame) * ((r / (resolution[0])) - 0.5 + (0.5 / resolution[0]) + (1.0 / resolution[0])))
            # cam_yt = cam_y + (fov(frame) * ((c / (resolution[0])) - 0.5 + (0.5 / resolution[0])))
            
            ref_vec = tuple(look_vec(roll, ref_pitch, ref_yaw))
            if len(search_factors[0]) - 1:
                search_tree[ref_vec] = create_search_tree(
                                            roll=roll,
                                            pitch=ref_pitch,
                                            yaw=ref_yaw,
                                            
                                            fov_horiz=ref_fov_horiz,
                                            fov_vert=ref_fov_vert,

                                            search_factors=[sf[1:] for sf in search_factors],

                                            coords=ref_coords,
                                            resolution=ref_resolution
                                        )
            else:
                search_tree[ref_vec] = ref_coords

    return search_tree


def draw_image(image: list[list[list[float]]], resolution: list[int], out_path: Path):
    fig = plt.figure(frameon=False)
    ax = plt.axes((0., 0., 1., 1.))
    fig.set_size_inches(resolution[0], resolution[1])
    ax.set_axis_off()
    ax.set_aspect('auto')
    fig.add_axes(ax)
    plt.imshow(np.clip(image, 0.0, 1.0))
    plt.savefig(out_path, dpi=1)
    # plt.show()


def plot_3d(star_files: list[Path], cmap: str = 'viridis'):
    fig = plt.figure()
    ax = plt.axes(projection='3d')

    max_radius: float = max([c['radius_ly']['max'] for c in star_classes])
    
    stars: dict[str, Any] = {}
    n_files: int = len(star_files)
    for nf, sf in enumerate(star_files):
        print(f'    {str(nf+1).rjust(len(str(n_files)))}/{n_files} - Reading from file {sf.name}', end='', flush=True)
        
        with open(sf, 'r') as sfr:
            stars = json.load(sfr)
        
        print(f' ({len(stars['stars'])} stars)')

        x_coords = [s['x'] for s in stars['stars']]
        y_coords = [s['y'] for s in stars['stars']]
        z_coords = [s['z'] for s in stars['stars']]
        radii = [s['radius'] / max_radius for s in stars['stars']]

        ax.scatter3D(x_coords, y_coords, z_coords, c=radii, cmap=cmap, norm=col.LogNorm())

    plt.show()


def test_look_vec(frames: int, camera_roll, camera_pitch, camera_yaw):
    fig = plt.figure()
    ax = plt.axes(projection='3d')
    
    ax.set_xlim(-1.0, 1.0)
    ax.set_ylim(-1.0, 1.0)
    ax.set_zlim(-1.0, 1.0)
    
    for f in range(frames):
        cam_look_vec = look_vec(camera_roll(f), camera_pitch(f), camera_yaw(f))
        ax.quiver(0.0, 0.0, 0.0, cam_look_vec[0], cam_look_vec[1], cam_look_vec[2], color=f'#{hex(int(255*f/frames))[2:].zfill(2)}0000')

    plt.show()


def test_look_vecs(cam_look_vecs, cam_look_vec, look_vec_outer, ax):
    for row in cam_look_vecs:
        for v in row:
            ax.quiver(0.0, 0.0, 0.0, v[0], v[1], v[2])
            
    ax.quiver(0.0, 0.0, 0.0, look_vec_outer[0], look_vec_outer[1], look_vec_outer[2], color='red')
    ax.quiver(0.0, 0.0, 0.0, cam_look_vec[0], cam_look_vec[1], cam_look_vec[2], color='green')

    plt.show()


def test_search_tree(search_tree: dict, ax, depth: int):
    for v in search_tree:
        ax.quiver(0.0, 0.0, 0.0, v[0], v[1], v[2], color=f'#0000{hex(int((depth+1)*127))[2:].zfill(2)}')

        if type(search_tree[v]) is dict:
            test_search_tree(search_tree[v], ax, depth+1)
        else:
            pass # ax.text(v[0], v[1], v[2], str(search_tree[v]))