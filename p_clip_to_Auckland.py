#%%
import geopandas as gpd

#%% get boundary of study location
sample_loc = 'Auckland, New Zealand'

#%% load data
#%% trajectories, sensitive points removed
traj_gdf_nf_active_desc_stps_senpts_rmvd = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog.parquet')

#%% clip trajectories to boundary
%%time
import p_preprocessing as pping
traj_sa = pping.get_clip_studyarea(sample_loc, traj_gdf_nf_active_desc_stps_senpts_rmvd )
traj_sa.to_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog_studyarea.parquet')


#%% 
import pandas as pd
import gc
print(len(traj_gdf_nf_active_desc_stps_senpts_rmvd))
print(len(traj_sa))

traj_gdf_nf_active_desc_stps_senpts_rmvd = pd.DataFrame()
del traj_gdf_nf_active_desc_stps_senpts_rmvd
gc.collect()


#%% recalculate metrics

# trajectory length
# number of points by user
# number of points by trajectory
# Radius of Gyration
# MCP by user
