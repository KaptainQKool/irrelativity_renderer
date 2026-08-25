from datetime import datetime
from typing import Any
import numpy as np

# today's date in format YYYY_MM_DD
TODAYS_DATE: str = datetime.today().strftime('%Y_%m_%d')

# set to an empty string to use the settings directly below
preset: str = ''

# the number of images to generate
frames: int = 1
# resolution of output image(s)
resolution: list[int] = [100, 100]
# field of view of camera
# in degrees
fov: float = 90.0
# folder to save output image(s) to
# inside the '{repo_root}/output' folder
# can contain additional subfolder names
# final file format:
#   '{folder}/image.png' if frames = 1
#   '{folder}/frameXX.png' if frames > 1
#     where XX = frame index (zfilled)
output_dir: str = TODAYS_DATE

# regex string for data files to match
# inside the '{repo_root}/star_catalogues/data' folder
data_files: str = 'generated/gaia_edr3/2026_08_24/*.json'
# how many stars to pull from each file (csv.gz files only)
# set to 0 to get all stars (not recommended)
get_stars_per_file: int = 100000
# file path to save star positions to
# inside the '{repo_root}/star_catalogues/data/generated' folder
# MUST be set and NOT an empty string
star_data_output_dir: str = f'gaia_edr3/{TODAYS_DATE}'
# how many csv files to look in at a time
# stars grabbed from each set of this many csv.gz files
# will be saved into a single json file along with a list
# of which files the stars were grabbed from
csv_files_per_output_file: int = 5

# coordinates of the galactic center
# (or whatever coordinate origin you want to use)
# it's a method because it's more readable this way
def galactic_center() -> list[float]:
    # https://en.wikipedia.org/wiki/Sagittarius_A*
    # https://astronomy.stackexchange.com/questions/54280/how-to-get-star-position-from-the-gaia-data-set
    distance_ly: float = 26996.0
    ra: float = (360 / 24) * (17 + (45 + (40.0409) / 60) / 60) # 17h 45m 40.0409s
    dec: float = -29 - (28.118 / (3600 * 1000)) # -29* 0' 28.118"
    
    x: float = distance_ly * np.sin(np.deg2rad(ra)) * np.cos(np.deg2rad(dec))
    y: float = distance_ly * np.sin(np.deg2rad(ra)) * np.sin(np.deg2rad(dec))
    z: float = distance_ly * np.cos(np.deg2rad(ra))
    
    return [x, y, z]

# max distance in ly from galactic center
# discards stars outside the milky way
max_distance = 10000000


PRESETS: dict[str, dict[str, Any]] = {
    '': {
        'frames': frames,
        'resolution': resolution,
        'fov': fov,
        'output_dir': output_dir,
        
        'data_files': data_files,
        'get_stars_per_file': get_stars_per_file,
        'star_data_output_dir': star_data_output_dir,
        'csv_files_per_output_file': csv_files_per_output_file,
        
        'galactic_center': galactic_center(),
        'max_distance': max_distance
    },
    
    'gaia_edr3_save': {
        'frames': 0,
        'resolution': [0, 0],
        'fov': 0.0,
        'output_dir': '',
        
        'data_files': 'gaia_edr3/GaiaSource_*.csv.gz',
        'get_stars_per_file': 100000,
        'star_data_output_dir': f'gaia_edr3/{TODAYS_DATE}',
        'csv_files_per_output_file': 10,
        
        'galactic_center': [
            26996.0 * np.sin(np.deg2rad((360 / 24) * (17 + (45 + (40.0409) / 60) / 60))) * np.cos(np.deg2rad(-29 - (28.118 / (3600 * 1000)))),
            26996.0 * np.sin(np.deg2rad((360 / 24) * (17 + (45 + (40.0409) / 60) / 60))) * np.sin(np.deg2rad(-29 - (28.118 / (3600 * 1000)))),
            26996.0 * np.cos(np.deg2rad((360 / 24) * (17 + (45 + (40.0409) / 60) / 60)))
        ],
        'max_distance': 10000000
    }
}

r_sun_to_ly: float = 0.0000000735355
temp_to_peak_wl = lambda T: 2897772.9 / T
star_classes: list[dict[str, Any]] = [
    {
        'class': 'O',
        'radius': {
            'max': 700,
            'min': 6.6
        },
        'temp': {
            'max': 50000,
            'min': 33000
        },
        'luminosity': {
            'max': 1000000,
            'min': 30000
        },
        'wl_var': {
            'max': 1500,
            'min': 500
        },
        'weight': 3
    },
    {
        'class': 'B',
        'radius': {
            'max': 6.6,
            'min': 1.8
        },
        'temp': {
            'max': 33000,
            'min': 10000
        },
        'luminosity': {
            'max': 30000,
            'min': 25
        },
        'wl_var': {
            'max': 1500,
            'min': 500
        },
        'weight': 12000
    },
    {
        'class': 'A',
        'radius': {
            'max': 1.8,
            'min': 1.4
        },
        'temp': {
            'max': 10000,
            'min': 7300
        },
        'luminosity': {
            'max': 25,
            'min': 5
        },
        'wl_var': {
            'max': 1500,
            'min': 500
        },
        'weight': 61000
    },
    {
        'class': 'F',
        'radius': {
            'max': 1.4,
            'min': 1.15
        },
        'temp': {
            'max': 7300,
            'min': 6000
        },
        'luminosity': {
            'max': 5,
            'min': 1.5
        },
        'wl_var': {
            'max': 1500,
            'min': 500
        },
        'weight': 300000
    },
    {
        'class': 'G',
        'radius': {
            'max': 1.15,
            'min': 0.96
        },
        'temp': {
            'max': 6000,
            'min': 5300
        },
        'luminosity': {
            'max': 1.5,
            'min': 0.6
        },
        'wl_var': {
            'max': 1500,
            'min': 500
        },
        'weight': 760000
    },
    {
        'class': 'K',
        'radius': {
            'max': 0.96,
            'min': 0.7
        },
        'temp': {
            'max': 5300,
            'min': 3900
        },
        'luminosity': {
            'max': 0.6,
            'min': 0.08
        },
        'wl_var': {
            'max': 1500,
            'min': 500
        },
        'weight': 1200000
    },
    {
        'class': 'M',
        'radius': {
            'max': 0.7,
            'min': 0.001
        },
        'temp': {
            'max': 3900,
            'min': 2300
        },
        'luminosity': {
            'max': 0.08,
            'min': 0.0003
        },
        'wl_var': {
            'max': 1500,
            'min': 500
        },
        'weight': 7600000
    }
]
for c in star_classes:
    c['peak_wl'] = {
        'max': temp_to_peak_wl(c['temp']['min']),
        'min': temp_to_peak_wl(c['temp']['max'])
    }
    c['radius_ly'] = {
        'max': r_sun_to_ly * c['radius']['max'],
        'min': r_sun_to_ly * c['radius']['min']
    }
