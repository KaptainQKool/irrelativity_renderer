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
import json


def render_frames(
        preset: str,
        frames: int,
        resolution: list[int],
        fov: float,
        output_dir: str,
        data_files: str,
        get_stars_per_file: int,
        star_data_output_dir: str,
        csv_files_per_output_file: int,
        galactic_center: list[float],
        max_distance: float
    ):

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
    print(f'    Got {n_files} files')
    # plot_3d(star_files, cmap='viridis')

    print(colored('\n  RENDERING FRAMES', 'magenta'))
    
    image: list[list[list[float]]] = []
    stars: dict[str, Any] = {}
    for frame in range(frames):
        print(f'    {str(frame+1).rjust(len(str(frames)))}/{frames}'+colored(f' - Rendering frame {frame+1}', 'yellow'))

        image = [[[0.0 for _ in range(3)] for _ in range(resolution[1])] for _ in range(resolution[0])]
        
        for nf, sf in enumerate(star_files):
            print(f'    {str(nf+1).rjust(len(str(n_files)) + 4 + 2*len(str(frames)))}/{n_files} - Reading from file {sf.name}', end='')
            
            with open(sf, 'r') as sfr:
                stars = json.load(sfr)

            print(f' ({len(stars['stars'])} stars)')

            #
        
        out_dir_path: Path = Path(__file__).parent.parent / 'output' / output_dir
        out_dir_path.mkdir(parents=True, exist_ok=True)
        out_file_path = out_dir_path / ('image.png' if frames == 1 else f'frame{str(frame+1).zfill(len(str(frames)))}.png')

        print(f'    {''.rjust(4 + 2*len(str(frames)))}Saving image to {out_file_path}...')
        draw_image(image, resolution, out_file_path)

    print(colored(f'    Rendered {frames} frame{'' if frames == 1 else 's'}', 'green')+'\n')


def draw_image(image: list[list[list[float]]], resolution: list[int], out_path: Path):
    fig = plt.figure(frameon=False)
    ax = plt.axes((0., 0., 1., 1.))
    fig.set_size_inches(resolution[0], resolution[1])
    ax.set_axis_off()
    ax.set_aspect('auto')
    fig.add_axes(ax)
    plt.imshow(image)
    plt.savefig(out_path, dpi=1)
    # plt.show()


def plot_3d(star_files: list[Path], cmap: str = 'viridis'):
    fig = plt.figure()
    ax = plt.axes(projection='3d')

    max_radius: float = max([c['radius_ly']['max'] for c in star_classes])
    
    stars: dict[str, Any] = {}
    n_files: int = len(star_files)
    for nf, sf in enumerate(star_files):
        print(f'    {str(nf+1).rjust(len(str(n_files)))}/{n_files} - Reading from file {sf.name}', end='')
        
        with open(sf, 'r') as sfr:
            stars = json.load(sfr)
        
        print(f' ({len(stars['stars'])} stars)')

        x_coords = [s['x'] for s in stars['stars']]
        y_coords = [s['y'] for s in stars['stars']]
        z_coords = [s['z'] for s in stars['stars']]
        radii = [s['radius'] / max_radius for s in stars['stars']]

        ax.scatter3D(x_coords, y_coords, z_coords, c=radii, cmap=cmap, norm=col.LogNorm())

    plt.show()