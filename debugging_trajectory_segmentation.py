
#%% import libraries and set working directory
import os 
#os.chdir(r'\\tsclient\R\AdvancedCloaking')
#os.chdir('R:/AdvancedCloaking/data/')
#os.chdir('/Volumes/ressci202400127-anonymisationdata/AdvancedCloaking/data/')
os.chdir('E:/')
print('current working directory:', os.getcwd())
import geopandas as gpd
import pandas as pd
import numpy as np


import movingpandas as mpd
import warnings
warnings.filterwarnings("ignore")

from importlib import reload
import p_preprocessing as pping
import datetime as dt
import p_senpoi_seg as senpoi


#%% debugging
import p_trajseg as tseg
reload(tseg)
#%%
# trajectory with long stops marked
traj_gdf_nf_active_desc_stps = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps.parquet') 
#%% work with one random user
u = traj_gdf_nf_active_desc_stps.groupby('uid').size().sort_values(ascending=True).head(1).reset_index()['uid'].unique()[0]
u_traj_gdf_nf_active_desc_stps = traj_gdf_nf_active_desc_stps[traj_gdf_nf_active_desc_stps['uid']== u]
print(len(u_traj_gdf_nf_active_desc_stps)) # 10,456

#%%
print(list(u_traj_gdf_nf_active_desc_stps.columns))
u_traj_gdf_nf_active_desc_stps.tid.unique()[0] # date and uid


#%% TRAJECTPRY SEGMENTATION - for full trajectory collection, not by user (split by user, but calculated for full sample)
reload(tseg)
#%% (1) splitting trajectory at 1 hour gaps
u_t_seg_gaps = tseg.get_traj_seg_gaps(u_traj_gdf_nf_active_desc_stps)
# (2) splitting at stops: 90 seconds in 50m
tseg.get_traj_mov_seg(u_t_seg_gaps)
# (3) find missing trajectory points (i.e., stop segments)
tseg.get_traj_stop_seg(u_t_seg_gaps)
del u_t_seg_gaps


#%% final segmented df: merge df of points together
reload(tseg)

movement_segments_segpoints = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/movement_segments_segpoints.parquet')
stop_segments_segpoints = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/stop_segments_segpoints.parquet')

tseg.get_segmented_traj(movement_segments_segpoints, stop_segments_segpoints, 'points')


#%% final segmented df: merge df of lines together
reload(tseg)

movement_segments_seglines = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/movement_segments_seglines.parquet')
stop_segments_segpoints_seglines = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/stop_segments_segpoints_seglines.parquet')

tseg.get_segmented_traj(movement_segments_seglines, stop_segments_segpoints_seglines, 'lines')


# %%
