#%% import libraries and set working directory
import os 
os.chdir(r'\\tsclient\R\AdvancedCloaking')
#os.chdir('R:/AdvancedCloaking/data/')
#os.chdir('/Volumes/ressci202400127-anonymisationdata/AdvancedCloaking/data/')
print('current working directory:', os.getcwd())

import geopandas as gpd
import pandas as pd
import numpy as np


import movingpandas as mpd
import warnings
warnings.filterwarnings("ignore")

from importlib import reload
import p_preprocessing as pping



#%% data sample specific
sample_loc = 'London, United Kingdom'
sample_loc_dt = 'Europe/London'
mcp_level = 95
local_crs = 27700

# osm building outlines downloaded from geofabrik
# only 164 MB, crashes kernel when trying to load from Research Drive
gdf_buildings = gpd.read_file('E:/data/POI/25102024_greater-london-latest-free.shp/gis_osm_buildings_a_free_1.shp')

#%% load and manipluate trajectories
%%time
traj_gdf = gpd.read_file('data/Maike_export_240223_London_BritishNationalGrid.gpkg')
traj_gdf = traj_gdf[['id', 'capture_time', 'file_name', 'geometry']].copy()

traj_gdf['datetime'] = pd.to_datetime(traj_gdf['capture_time'])
traj_gdf['date'] = traj_gdf['datetime'].dt.date
print('crs', traj_gdf.crs) # EPSG:27700, OSGB36
traj_gdf['lng_27700'] = traj_gdf.geometry.x
traj_gdf['lat_27700'] = traj_gdf.geometry.y
print(traj_gdf.date.nunique()) # data for 87 days

# add missing columns
# columns needed: uid, tid, datetime, lng, lat, point_id, date
traj_gdf['unix_timestamp'] = traj_gdf['datetime'].apply(lambda x: x.timestamp())
traj_gdf['uid'] = 'mgat'
traj_gdf['tid'] = traj_gdf['file_name'].str.split('.').str[0] + '_' + traj_gdf['uid']
traj_gdf['point_id'] = traj_gdf['id']


#distinguish between weekdays and weekends (Saturday=5, Sunday=6)
traj_gdf['is_weekend'] = traj_gdf['datetime'].dt.weekday >= 5
traj_gdf.head()


#%%



#%% START PROCESSING DATA
#%% check all required columns are present
pping.check_columns(traj_gdf)

#%% (1) noise filter data and get rog because data is in skomb format already
%%time
reload(pping)
traj_gdf_nf = pping.get_nf_traj(traj_gdf)
traj_gdf_nf.head()

#%% (2) find active users
# must have a minimum number of points within a certain daily time range
# i.e., 12 points between 8 am and 8pm daily, for at least 14 days (~ 1 point per hour)
traj_gdf_nf_active = pping.get_active_users(traj_gdf_nf)


#%% (3) add more info to traj, i.e., total distance travelled by user, median sampling interval, MCP by user 
%%time
reload(pping)
traj_gdf_nf_active_desc = pping.get_traj_descstats(traj_gdf_nf_active, mcp_level, local_crs)
print(traj_gdf_nf_active_desc.crs)
traj_gdf_nf_active_desc.head()



#%% (4) create a table with descriptive statistics on data sample
reload(pping)
pping.get_descstats_table(traj_gdf_nf_active_desc, sample_loc)





#%% GET STOP POINTS
%%time
import s_stopdetection as stpdt
reload(stpdt)
traj_stop_points, lng_stops_lines, traj_gdf_nf_active_desc_stps = stpdt.get_mpd_stop_points(df=traj_gdf_nf_active_desc, stay_lenght_s=180, stay_diameter_m=65)
print(traj_gdf_nf_active_desc_stps.stop_id.nunique()) # added info on stop segments to 'raw' trajectory
#%% check stop ids are as expected
print(len(traj_stop_points)) # stop points only
print(traj_gdf_nf_active_desc_stps.stop_id.nunique())# full trajectory with info on stop segments, not stop points
# number of unique stop segments should match number of stop points
print(len(traj_stop_points) == traj_gdf_nf_active_desc_stps.stop_id.nunique())
# check that stop ids are the same
test = traj_stop_points.copy()
test['test'] = np.where(test['stop_id'].isin(traj_gdf_nf_active_desc_stps.stop_id.unique()), 'value in list', 'value not in list')
test['test'].unique() # all values in list, as expected




#%% CLUSTERING - cluster stop points, and ranking clusters for cloaking
%%time 
import s_clustering as clst
reload(clst)
rank_clustered_stppts, cluster_centroid_ranked = clst.get_ranked_clusters(traj_stop_points, 0.06, 4)
#%% check whether stop ids have changed
print(rank_clustered_stppts.stop_id.nunique())
print(traj_stop_points.stop_id.nunique())
# all stop_id from rank_clu... must be in traj_stop...
rank_clustered_stppts_test = rank_clustered_stppts.copy()
rank_clustered_stppts_test['test'] = np.where(rank_clustered_stppts_test['stop_id'].isin(traj_stop_points.stop_id.unique()), 'value in list', 'value not in list')
rank_clustered_stppts_test['test'].unique()



#%% REMOVE TRAJECTORY POINST IN PROXIMITY TO HEALTH POIremove trajectory points in proximity to health poi
#%% (1) apply function to get trajectory segments 
%%time
reload(pping)
traj_seg, traj_seg_lines = pping.get_traj_segments(traj_gdf_nf_active_desc_stps)


#%% (2) get health POI, match to building footprint, buffer footprint by 30m (or 50m)
%%time
reload(pping)
traj_seg_poi_removed, il_poi = pping.get_traj_poi_removed(osm_location = sample_loc, lng_stops_lines_df = lng_stops_lines, traj_seg_lines_df= traj_seg_lines, traj_seg_pts_df = traj_seg, bldng_fttprnt_df= gdf_buildings, expected_crs=local_crs)
print(il_poi)
traj_seg_poi_removed.head() 



#%% check stop_id is still the same after segmenting trajectories
print(seg_poi_removed_length_rog.stop_id.nunique())
seg_poi_removed_length_rog_test_stops = seg_poi_removed_length_rog.copy()
# only look at stop segments
seg_poi_removed_length_rog_test_stops = seg_poi_removed_length_rog_test.dropna(subset=['stop_id'])
seg_poi_removed_length_rog_test_stops['test'] = np.where(seg_poi_removed_length_rog_test_stops['stop_id'].isin(traj_stop_points.stop_id.unique()), 'value in list', 'value not in list')
print(seg_poi_removed_length_rog_test_stops['test'].unique()) 


#######################################################
#%% CLOAKING
# prep data: only one uid column, crs in m
# remove duplicate columns
rank_clustered_stppts = pping.get_crs_projected(rank_clustered_stppts, expected_crs=local_crs)
rank_clustered_stppts['lng'] = rank_clustered_stppts.geometry.x
rank_clustered_stppts['lat'] = rank_clustered_stppts.geometry.y
print('cluster size (# of stop points):\n',rank_clustered_stppts.groupby('cluster_id')['stop_id'].size().reset_index())

rank_clustered_stppts.rename(columns={'uid_x': 'uid'}, inplace=True)
#%% store clustered stop points, i.e., no noise
l_rank_clustered_stppts = rank_clustered_stppts.stop_id.unique().tolist()
len(l_rank_clustered_stppts)

#%% add trajectory length  after removing poi
%%time
reload(pping)
# get traj length for poi removed trajectory
# rename raw columns
raw_columns = ['rog_km', 't_si_sec', 't_l_m', 'u_dist_km', 'u_si_sec_median', 'mcp_geometry', 'u_mcp_area_m2', 'u_mcp_area_km2']
traj_seg_poi_removed.rename(columns={col: col + '_raw' for col in raw_columns}, inplace=True)

seg_poi_removed_length = pping.get_traj_descstats(traj_seg_poi_removed, mcp_level, local_crs)
seg_poi_removed_length.rename(columns={col: col + '_poi_rmvd' for col in raw_columns}, inplace=True)


print(seg_poi_removed_length.dtypes)
# add datetime column
#seg_poi_removed_length = pping.get_datetime(seg_poi_removed_length, sample_loc_dt)
seg_poi_removed_length.head()

#%% get RoG after POI removal
# get RoG
seg_poi_removed_length_rog = pping.get_rog(seg_poi_removed_length)
seg_poi_removed_length_rog.rename(columns={'rog_km': 'rog_km_poi_removed'}, inplace=True)

seg_poi_removed_length_rog.head()

#%% add info on clustered stop points to df
print('all stop points, including noise: ', seg_poi_removed_length_rog.stop_id.nunique())
print('clustered stop points, i.e. no noise: ', len(l_rank_clustered_stppts))

seg_poi_removed_length_rog['stop_id_clustered']= np.where(seg_poi_removed_length_rog['stop_id'].isin(l_rank_clustered_stppts), seg_poi_removed_length_rog['stop_id'], False)

#%% drop False from list
l_cstp_seg_poi_removed_length_rog = seg_poi_removed_length_rog.stop_id_clustered.unique().tolist()
l_cstp_seg_poi_removed_length_rog = [item for item in l_cstp_seg_poi_removed_length_rog if item]
print(len(l_cstp_seg_poi_removed_length_rog))
# check that stop ids are the same
set(l_cstp_seg_poi_removed_length_rog).issubset(l_rank_clustered_stppts)


#%% repeat cloaking 100 times to look at median information (and other metrics)
%%time
import c_cloaking as clk
reload(clk)

ni =2
cloaked_t_final, t_cloaked_rpt_il_raw_df, t_cloaked_rpt_il_df, t_cloaked_rpt_chngL_raw_df, t_cloaked_rpt_chngL_poirmvd_df, t_cloaked_rpt_chngMCP_raw_df, t_cloaked_rpt_chngMCP_poirmvd_df, t_cloaked_rpt_chngRoG_raw_df, t_cloaked_rpt_chngRoG_poirmvd_df = clk.cloaking_traj(ni, seg_poi_removed_length_rog, rank_clustered_stppts, [2, 4, 5, 10], mcp_level, [range(100,151), range(200,301), range(400,501)], expected_crs = local_crs)

#####################################################################################################################
#%% duration metric after cloaking
# number of (clustered) stop points remaining after cloaking, ignoring False stop ids
cloaked_t_final[cloaked_t_final['stop_id_clustered'].astype(bool)].groupby(['og_cloaking_range', 'siglvl'])['stop_id_clustered'].nunique()
#%% check stop_id is still the same after cloaking - by cloaking method
cloaked_t_final['cloaking_method'] = cloaked_t_final['og_cloaking_range'].str.replace(' ', '') + '_sigloc' + cloaked_t_final['siglvl'].astype(str)

grouped_clkmthd = cloaked_t_final.groupby(['cloaking_method'])
rank_clustered_stppts_clked_l = []

for clkmthd, clkmthd_df in grouped_clkmthd:
    rank_clustered_stppts_aclk = rank_clustered_stppts.copy()

    print(f'cloaking method: {clkmthd[0]}')

    # get list of (clustered) stops after cloaking
    l_stops_aclkng = clkmthd_df.stop_id_clustered.unique().tolist()
    # not interested in False, drop False from list
    l_stops_aclkng = [item for item in l_stops_aclkng if item]
    #print('number of stops after cloaking', len(l_stops_aclkng))

    # set duration at cloaked stop to 0 seconds
    rank_clustered_stppts_aclk['cloaking_method'] = clkmthd[0]    # adding info on cloaking method
    rank_clustered_stppts_aclk['duration_s_aclkng'] = np.where(rank_clustered_stppts_aclk['stop_id'].isin(l_stops_aclkng), rank_clustered_stppts_aclk['duration_s'], 0)
    #print(rank_clustered_stppts[rank_clustered_stppts['duration_s_aclkng'] != 0]['duration_s_aclkng'].nunique()) # works

    rank_clustered_stppts_clked_l.append(rank_clustered_stppts_aclk)

rank_clustered_stppts_clked_df = pd.concat(rank_clustered_stppts_clked_l)
    
rank_clustered_stppts_clked_df.cloaking_method.unique()    

#%%
rank_clustered_stppts_clked_l[0]
#%%
rank_clustered_stppts_clked_df.groupby(['cloaking_method','cluster_id'])['stop_id'].size()


#####################################################################################################################

#%% number of trajectory points after cloaking, depending on cloaking parameters
print(f'number of trajectory points before cloaking: {seg_poi_removed_length_rog.point_id.nunique()}')
cloaked_t_final.groupby(['uid', 'og_cloaking_range', 'siglvl'])['point_id'].size()


#%%
cloaked_t_rpt_il_stats_final = t_cloaked_rpt_il_df.groupby(['og_cloaking_range', 'siglvl'])['il_per_u'].agg(
    median_infoloss=('median'), 
    max_infoloss=('min'),
    min_infoloss=('max'),
    std_infoloss=('std')).round(2).reset_index()
cloaked_t_rpt_il_stats_final
#%% il raw - exactly the same as poi removed 
cloaked_t_rpt_il_raw_stats_final = t_cloaked_rpt_il_raw_df.groupby(['uid', 'og_cloaking_range', 'siglvl'])['il_per_u_raw'].agg(['median', 'min', 'max', 'std']).reset_index()
cloaked_t_rpt_il_raw_stats_final

#%%
t_cloaked_rpt_changeL_raw_stats_final = t_cloaked_rpt_chngL_raw_df.groupby(['uid', 'og_cloaking_range', 'siglvl'])['decrease_dist_u_per'].agg(['median', 'min', 'max', 'std']).reset_index()
t_cloaked_rpt_changeL_raw_stats_final


#%% export data
%%time
cloaked_t_rpt_il_stats_final.to_csv(f'R:/AdvancedCloaking/stats/t_cloaked_95mcp_{ni}rpt_il_stats.csv', index=False)
t_cloaked_rpt_il_df.to_parquet(f'R:/AdvancedCloaking/stats/t_cloaked_95mcp_{ni}rpt_il.parquet', engine='pyarrow')

t_cloaked_rpt_changeL_stats_final.to_csv(f'R:/AdvancedCloaking/stats/t_cloaked_95mcp_{ni}rpt_changeL_stats.csv', index=False)
t_cloaked_rpt_changeL_df.to_parquet(f'R:/AdvancedCloaking/stats/t_cloaked_95mcp_{ni}rpt_changeL.parquet', engine='pyarrow')

cloaked_t_final.to_parquet('output/cloaked/strava_cloaked_95mcp.parquet', engine='pyarrow')  



#%% number of trajectories
print(f'number of trajectories before cloaking: {traj_collection_tc_pts_27700_length.tid.nunique()}')
print(f'number of trajectories after cloaking: {cloaked_t_final.tid.nunique()}')

#%% visualising metrics boxplot 
#%%
reload(clk)
clk.get_metrics_chart('boxplot', t_cloaked_rpt_il_df, traj_collection_tc_pts_27700_length, 'il_per_u', 'information loss', nit=ni, add_median = True)
#%%
clk.get_metrics_chart('violinplot', t_cloaked_rpt_il_df, traj_collection_tc_pts_27700_length, 'il_per_u', 'information loss', nit=ni)

#%%
reload(clk)
clk.get_metrics_chart('boxplot', t_cloaked_rpt_chngL_raw_df, seg_poi_removed_length, 'decrease_dist_u_per', 'decrease in in distance travelled', nit=ni, add_median = True)
#%%
clk.get_metrics_chart('violinplot', t_cloaked_rpt_changeL_df, traj_collection_tc_pts_27700_length, 'decrease_dist_u_per', 'decrease in distance travelled', nit=ni)




#%% Kruskal Wallis and Smirnov Kolmonorow tests
# prep data
#cloaked_t_final['cloaking_method'] = cloaked_t_final['og_cloaking_range'].astype(str) + '_siglvl' + cloaked_t_final['siglvl'].astype(str) + '_mcp' + cloaked_t_final['mcp_per'].astype(str)
t_cloaked_rpt_il_df['cloaking_method'] = t_cloaked_rpt_il_df['og_cloaking_range'].astype(str) + '_siglvl' + t_cloaked_rpt_il_df['siglvl'].astype(str)
cloaked_groups_mthd = [t_cloaked_rpt_il_df[t_cloaked_rpt_il_df['cloaking_method'] == group]['il_per_u'].values for group in t_cloaked_rpt_il_df['cloaking_method'].unique()]

#%%
from scipy import stats
from statsmodels.sandbox.stats.multicomp import multipletests
# Krsukal Wallis
KW_statistic, KW_p_value = stats.kruskal(*cloaked_groups_mthd)

print("Kruskal-Wallis H-test statistic:", KW_statistic) # 1170
print("p-value:", KW_p_value) # 3.2453412918005705e-244

# useless for the whole data sample? significant differences between all cloaking methods
# Pairwise Kruskal-Wallis test between groups (manual Dunn's Test approach)
# List of unique groups
groups = t_cloaked_rpt_il_df['cloaking_method'].unique()

# Store results of pairwise tests
pairwise_results = []

# Perform pairwise comparisons between all groups
for i in range(len(groups)):
    for j in range(i+1, len(groups)):
        group_i = t_cloaked_rpt_il_df[t_cloaked_rpt_il_df['cloaking_method'] == groups[i]]['il_per_u'].values
        group_j = t_cloaked_rpt_il_df[t_cloaked_rpt_il_df['cloaking_method'] == groups[j]]['il_per_u'].values
        
        # Perform the Mann-Whitney U test (as part of Dunn's test)
        u_stat, p_val = stats.mannwhitneyu(group_i, group_j, alternative='two-sided')
        
        # Store the results
        pairwise_results.append((groups[i], groups[j], u_stat, p_val))

# Convert the results to a DataFrame
results_df = pd.DataFrame(pairwise_results, columns=['Group 1', 'Group 2', 'U-Statistic', 'P-Value'])

# Adjust p-values for multiple comparisons using the Bonferroni correction
results_df['Adj P-Value'] = multipletests(results_df['P-Value'], method='bonferroni')[1]

# Display the results
print("\nPairwise comparison results (with adjusted p-values):")
print(results_df)

results_df.to_csv('R:/AdvancedCloaking/stats/Pairwise_Mann-Whitney_Utest.csv', index=False)


# look at specific groups instead
# i.e. same cloaking range but different sig level

# or same sig level but different cloaking ranges

#%% Smirnov Kolmonorow 
