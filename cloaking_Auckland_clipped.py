#%% load libraries
import numpy as np
import geopandas as gpd
import pandas as pd

from importlib import reload

import c_mcp_debugging as mcp
import c_cloaking_debugging as clk


#%% only load data needed for cloaking
sample_loc = 'Auckland, New Zealand'
mcp_level = 95
local_crs = 2193

rank_clustered_stppts = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/rank_clustered_stppts.parquet')
traj_gdf_nf_active_desc_stps_senpts_rmvd = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps_senpts_rmvd.parquet')
mcp_sigloc_poly = mcp.get_sigloc_mcp(rank_clustered_stppts, mcp_level = mcp_level, expected_crs=local_crs)

#%% cloaking with updated function, including metrics
#%% PREP data for cloaking -  add info on clustered stop points, i.e., no noise,  to df
%%time
#traj_gdf_nf_active_desc_stps_senpts_rmvd['stop_id_clustered'] = np.where(traj_gdf_nf_active_desc_stps_senpts_rmvd['stop_id'].isin(rank_clustered_stppts.stop_id.unique().tolist()), traj_gdf_nf_active_desc_stps_senpts_rmvd['stop_id'], np.nan)
#traj_gdf_nf_active_desc_stps_senpts_rmvd['stop_id_clustered'].isna().any()
#traj_gdf_nf_active_desc_stps_senpts_rmvd.rename(columns={col: f'{col}_raw' for col in ['tid_n_point_id', 'uid_n_point_id']}, inplace=True)

# fix na values for trajectories with close to 0m length
import p_preprocessing as pping
reload(pping)
traj_gdf_nf_active_desc_stps_senpts_rmvd.drop(columns=['t_si_sec_raw', 't_l_m_raw', 'u_dist_km_raw', 'u_si_sec_median_raw', 'u_si_sec_median_raw', 'mcp_geometry_raw', 'u_mcp_area_m2_raw', 'u_mcp_area_km2_raw', 'tid_n_point_id_raw', 'uid_n_point_id_raw'], inplace=True)
traj_gdf_nf_active_desc_stps_senpts_rmvd = pping.get_traj_descstats(traj_gdf_nf_active_desc_stps_senpts_rmvd, 95, local_crs)
traj_gdf_nf_active_desc_stps_senpts_rmvd.rename(columns={col: f'{col}_raw' for col in ['t_l_m', 'u_dist_km', 'u_si_sec_median', 'u_si_sec_median', 'mcp_geometry', 'u_mcp_level', 'u_mcp_area_m2', 'u_mcp_area_km2', 'tid_n_point_id', 'uid_n_point_id', 't_si_sec']}, inplace=True)

#%% CLOAKING
#%% TWO SIGNFICANT LOCATIONS, 100 to 150m
%%time
reload(clk)

# 47.31 RAM before cloaking

# save metrics to parquet, repeat 10 times
for r in range(10):
    clk.get_cloaked_traj(r, traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 2, range(100,150), expected_crs = local_crs)
# 3h47 min
# %% change outtput path
reload(clk)

# one repeat took from 23:37 ti 23:58 --> 20 minutes
for r in range(31,101):
    clk.get_cloaked_traj(r, traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 2, range(100,151), expected_crs = local_crs)
# 78 RAM while running


#%% TWO SIGNFIICANT LOCATIONS, 200 to 300m
%%time
reload(clk)

for r in range(101):
    clk.get_cloaked_traj(r, traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 2, range(200,301), expected_crs = local_crs)

#%% TWO SIGNIFICANT LOCATIONS, 400 to 500m
%%time
reload(clk)

for r in range(101):
    clk.get_cloaked_traj(r, traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 2, range(400,501), expected_crs = local_crs)





#%% FIVE SIGNFICANT LOCATIONS, 100 to 150m
%%time
reload(clk)

for r in range(101):
    clk.get_cloaked_traj(r, traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 5, range(100,151), expected_crs = local_crs)

#%% FIVE SIGNFIICANT LOCATIONS, 200 to 300m
%%time
reload(clk)

for r in range(101):
    clk.get_cloaked_traj(r, traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 5, range(200,301), expected_crs = local_crs)

#%% FIVE SIGNIFICANT LOCATIONS, 400 to 500m
%%time
reload(clk)

for r in range(101):
    clk.get_cloaked_traj(r, traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 5, range(400,501), expected_crs = local_crs)



#%% TEN SIGNFICANT LOCATIONS, 100 to 150m
%%time
reload(clk)

for r in range(101):
    clk.get_cloaked_traj(r, traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 10, range(100,151), expected_crs = local_crs)

#%% TEN SIGNFIICANT LOCATIONS, 200 to 300m
%%time
reload(clk)

for r in range(101):
    clk.get_cloaked_traj(r, traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 10, range(200,301), expected_crs = local_crs)

#%% TEN SIGNIFICANT LOCATIONS, 400 to 500m

%%time
reload(clk)

for r in range(101):
    clk.get_cloaked_traj(r, traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 10, range(400,501), expected_crs = local_crs)
