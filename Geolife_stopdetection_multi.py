
#%% load libraries and data
import pandas as pd
traj_gdf_nf_active_desc = gpd.read_parquet('D:/data/output/Geolife/clipped/preprocessing/geolife_clipped_nf_active_desc.parquet')
type(traj_gdf_nf_active_desc) # pandas not geopandas

#%% gpd instead
traj_gdf_nf_active_desc_gpd = gpd.GeoDataFrame(traj_gdf_nf_active_desc, geometry=gpd.points_from_xy(traj_gdf_nf_active_desc['lng_4326'], traj_gdf_nf_active_desc['lat_4326']), crs='EPSG:4326')



#%% split by user
for uid_value, group in traj_gdf_nf_active_desc_gpd.groupby('uid'):
    print(type(group))
    output_file = f'D:/data/output/Geolife/clipped/preprocessing/byUser/{uid_value}_geolife_clipped_nf_active_desc.parquet'
    
    group.to_parquet(output_file, engine='pyarrow')  
    print(f'written {output_file}')


#%% read one file to check type
t= gpd.read_parquet('D:/data/output/Geolife/clipped/preprocessing/byUser/1_geolife_clipped_nf_active_desc.parquet')
type(t)

#%% restarted kernel to save memory


#%% stop detection by user - multi threaded
#%% alternative approach
import os
import gc
import pandas as pd
import geopandas as gpd
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import s_stopdetection as stpdt
from importlib import reload
reload(stpdt)

def process_user_file(file_path, opath):
    try:
        # read parquet file into a GeoDataFrame
        user_df = gpd.read_parquet(file_path)
        uid = user_df.uid.unique()[0]
        print(f'processing user {uid}')

        # get stops
        traj_stop_points, lng_stops_lines, traj_gdf_nf_active_desc_stps = stpdt.get_mpd_stop_points(df=user_df, stay_lenght_s=180, stay_diameter_m=65, n_threads=1, lng = 'lng_4326', lat='lat_4326')

        # write stops to parquet for each user
        output_dir_pts = f'{opath}/traj_stop_points'
        if not os.path.exists(output_dir_pts):
            os.makedirs(output_dir_pts)
        
        output_file = f'{output_dir_pts}/{uid}_traj_stop_points.parquet'
        print(f'Writing to {output_file}')
        traj_stop_points.to_parquet(output_file)

        # write stop lines to parquet for each user
        output_dir_lns = f'{opath}/lng_stops_lines'
        if not os.path.exists(output_dir_lns):
            os.makedirs(output_dir_lns)
        
        output_file = f'{output_dir_lns}/{uid}_lng_stops_lines.parquet'
        print(f'Writing to {output_file}')
        lng_stops_lines.to_parquet(output_file)

        # write final traj df to parquet for each user
        output_dir_traj = f'{opath}/traj_gdf_nf_active_desc_stps'
        if not os.path.exists(output_dir_traj):
            os.makedirs(output_dir_traj)
        
        output_file = f'{output_dir_traj}/{uid}_traj_gdf_nf_active_desc_stps.parquet'
        print(f'Writing to {output_file}')
        traj_gdf_nf_active_desc_stps.to_parquet(output_file)


        # save on memory
        traj_stop_points = pd.DataFrame()
        lng_stops_lines = pd.DataFrame()
        traj_gdf_nf_active_desc_stps = pd.DataFrame()
        gc.collect()

    except Exception as e:
        print(f'Error processing {file_path.name}: {e}')

def get_stops_multi(max_workers, traj_path='D:/data/output/Geolife/clipped/preprocessing/byUser', opath='D:/data/output/Geolife/clipped/preprocessing/stops_byUser/'):
    # Open trajectory folder path
    traj_path = Path(traj_path)

    # Prepare for concurrent file processing
    with ThreadPoolExecutor(max_workers=max_workers) as executor:  # You can adjust max_workers based on system capability
        # Iterate over files and submit tasks for concurrent processing
        futures = []
        for file_path in traj_path.iterdir():
            if file_path.is_file() and file_path.suffix == '.parquet':
                # Pass cloaking_range as part of the task arguments
                futures.append(executor.submit(process_user_file, file_path, opath))
        
        # Wait for all tasks to complete
        for future in futures:
            future.result()  # This will raise an exception if the task failed
#%%
import os
max_workers = os.cpu_count()
max_workers

get_stops_multi(max_workers, traj_path='D:/data/output/Geolife/clipped/preprocessing/byUser_sample', opath='D:/data/output/Geolife/clipped/preprocessing/stops_byUser/')

#%%
get_stops_multi(max_workers, traj_path='D:/data/output/Geolife/clipped/preprocessing/byUser_1', opath='D:/data/output/Geolife/clipped/preprocessing/stops_byUser/')
