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
#traj_gdf_nf_active_desc_stps_senpts_rmvd['stop_id_clustered'] = np.where(traj_gdf_nf_active_desc_stps_senpts_rmvd['stop_id'].isin(rank_clustered_stppts.stop_id.unique().tolist()), traj_gdf_nf_active_desc_stps_senpts_rmvd['stop_id'], np.nan)
#traj_gdf_nf_active_desc_stps_senpts_rmvd['stop_id_clustered'].isna().any()
#traj_gdf_nf_active_desc_stps_senpts_rmvd.rename(columns={col: f'{col}_raw' for col in ['tid_n_point_id', 'uid_n_point_id']}, inplace=True)

#%% work with small sample 
u = traj_gdf_nf_active_desc_stps_senpts_rmvd.uid.sample(2).tolist()
u_traj_gdf_nf_active_desc_stps_senpts_rmvd = traj_gdf_nf_active_desc_stps_senpts_rmvd[traj_gdf_nf_active_desc_stps_senpts_rmvd['uid'].isin(u)]
#%% CLOAKING
%%time
reload(clk)

# 47.31 RAM before cloaking

# get cloaked traj and look at metrics only
tid_mcp_l_u,  clkd_traj_desc_m_uid, clkd_traj_desc_m_tid= clk.get_cloaked_traj(u_traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 2, range(100,150), expected_crs = local_crs)
# completed in 1min 44s


#%% look at information loss and trajectory length by MCP
# link to info of MCP - must know which tid is in which mcp/cluster
# interested in information loss related to trajectory length, by mcp
# get tids in MCP
#tid_mcp_l_u[0].head() # add information loss and trajectory length based on tid from clkd_traj_desc_m_tid
tid_mcp_df = pd.concat(tid_mcp_l_u)
tid_mcp_df = tid_mcp_df.merge(clkd_traj_desc_m_tid, on='tid', how='left')
#%%
tid_mcp_df.head() # HERE why are some values nan??