#%% free up some memory
clkd_traj_desc = pd.DataFrame()
del clkd_traj_desc
clkd_traj_gdf_nf_active_desc_stps_senpts_rmvd = pd.DataFrame()
del clkd_traj_gdf_nf_active_desc_stps_senpts_rmvd
gc.collect()





#%% add info from stop ranked to mcp (for JSD calculation)
clkd_traj_desc = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/cloaking/debugging/clkd_traj_desc.parquet')
clkd_traj_desc.columns



#%% cloaking with updated function, including metrics
#%% PREP data for cloaking
import numpy as np
# store clustered stop points, i.e., no noise
l_rank_clustered_stppts = rank_clustered_stppts.stop_id.unique().tolist()
len(l_rank_clustered_stppts)

# add info on clustered stop points to df
traj_gdf_nf_active_desc_stps_senpts_rmvd['stop_id_clustered'] = np.where(traj_gdf_nf_active_desc_stps_senpts_rmvd['stop_id'].isin(l_rank_clustered_stppts), traj_gdf_nf_active_desc_stps_senpts_rmvd['stop_id'], np.nan)
traj_gdf_nf_active_desc_stps_senpts_rmvd['stop_id_clustered'].isna().any()

#%% cloaking
%%time
import c_cloaking_debugging as clk
reload(clk)

#traj_gdf_nf_active_desc_stps_senpts_rmvd.rename(columns={col: f'{col}_raw' for col in ['tid_n_point_id', 'uid_n_point_id']}, inplace=True)

# get cloaked traj and look at metrics only
tid_mcp_l_u,  clkd_traj_desc_m_uid, clkd_traj_desc_m_tid= clk.get_cloaked_traj(traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 2, range(100,150), expected_crs = local_crs)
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