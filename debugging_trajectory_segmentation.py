
#%% import libraries and set working directory
import os 
os.chdir('E:/')
print('current working directory:', os.getcwd())
import geopandas as gpd

from importlib import reload


#%% debugging
import p_trajseg as tseg
reload(tseg)
#%%
# trajectory with long stops marked
traj_gdf_nf_active_desc_stps = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps.parquet') 



#%% TRAJECTPRY SEGMENTATION - for full trajectory collection, not by user (split by user, but calculated for full sample)
#%% (1) splitting trajectory at 1 hour gaps
%%time
u_t_seg_gaps = tseg.get_traj_seg_gaps(traj_gdf_nf_active_desc_stps)
del traj_gdf_nf_active_desc_stps
# (2) splitting at stops: 90 seconds in 50m
tseg.get_traj_mov_seg(u_t_seg_gaps)
# (3) find missing trajectory points (i.e., stop segments)
tseg.get_traj_stop_seg(u_t_seg_gaps)
del u_t_seg_gaps

# total 12h 39 mins
#%% final segmented df: merge df of points together
%%time
movement_segments_segpoints = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/movement_segments_segpoints.parquet')
stop_segments_segpoints = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/stop_segments_segpoints.parquet')
tseg.get_segmented_traj(movement_segments_segpoints, stop_segments_segpoints, 'points')
del movement_segments_segpoints, stop_segments_segpoints

#%% final segmented df: merge df of lines together
%%time
movement_segments_seglines = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/movement_segments_seglines.parquet')
stop_segments_segpoints_seglines = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/stop_segments_segpoints_seglines.parquet')
tseg.get_segmented_traj(movement_segments_seglines, stop_segments_segpoints_seglines, 'lines')
del movement_segments_seglines, stop_segments_segpoints_seglines

#%% look at outcome
traj_segpoints = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_seg_segpoints.parquet')

# 5GB of RAM before, 30GB after
# (size: 14102876, 27)
# %%
