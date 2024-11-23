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
traj_stop_points, lng_stops_lines = stpdt.get_mpd_stop_points(df=traj_gdf_nf_active_desc, stay_lenght_s=180, stay_diameter_m=65)


#%% CLUSTERING - cluster stop points, and ranking clusters for cloaking
%%time 
import s_clustering as clst
reload(clst)
rank_clustered_stppts, cluster_centroid_ranked = clst.get_ranked_clusters(traj_stop_points, 0.06, 4)

#%% mcp will be calculated in meters, set crs to local
rank_clustered_stppts_red = rank_clustered_stppts[['cluster_id', 'rank', 'stop_id', 'traj_id', 'geometry']]
del rank_clustered_stppts
rank_clustered_stppts_red = pping.get_crs_projected(rank_clustered_stppts_red, expected_crs=local_crs)
print(rank_clustered_stppts_red.crs)

rank_clustered_stppts_red['lng'] = rank_clustered_stppts_red.geometry.x
rank_clustered_stppts_red['lat'] = rank_clustered_stppts_red.geometry.y

print('cluster size (# of stop points):\n',rank_clustered_stppts_red.groupby('cluster_id')['stop_id'].size().reset_index())







#%% REMOVE TRAJECTORY POINST IN PROXIMITY TO HEALTH POIremove trajectory points in proximity to health poi
#%% (1) apply function to get trajectory segments 
%%time
reload(pping)
#strava_seg = pping.get_traj_segments(strava_nf_gdf_4326) # or traj_collection
traj_seg, traj_seg_lines = pping.get_traj_segments(traj_gdf_nf_active_desc)

#%% (2) get health POI, match to building footprint, buffer footprint by 30m (or 50m)
%%time
reload(pping)
traj_seg_poi_removed, il_poi = pping.get_traj_poi_removed(osm_location = sample_loc, lng_stops_lines_df = lng_stops_lines, traj_seg_lines_df= traj_seg_lines, traj_seg_pts_df = traj_seg, bldng_fttprnt_df= gdf_buildings, expected_crs=local_crs)
print(il_poi)
traj_seg_poi_removed.head() 



#######################################################
#%% CLOAKING
# prep data: only one uid column
# remove duplicate columns
rank_clustered_stppts_27700 = rank_clustered_stppts.to_crs(epsg=local_crs)
rank_clustered_stppts_27700.rename(columns={'uid_x': 'uid'}, inplace=True)
list(rank_clustered_stppts_27700.columns)

#%% add trajectory length and sampling rate columns
%%time
reload(pping)
# get traj length for original trajectory
#traj_collection_tc_pts_27700_length = pping.get_traj_length_sampling(traj_collection_tc_pts_27700)
# get traj length for poi removed trajectory
strava_seg_poi_removed_length = pping.get_traj_length_sampling(strava_seg_poi_removed)
# add datetime column
strava_seg_poi_removed_length = pping.get_datetime(strava_seg_poi_removed_length, 'Europe/London')
strava_seg_poi_removed_length.head()

#%%
print(strava_seg_poi_removed_length.traj_id_m.nunique()) #966, 937 after removing sensitive pois
#%% get total length per user

#%%
import c_cloaking_functions_Nov24 as clk
reload(mcp)



#%% repeat cloaking 100 times to look at median information (and other metrics)
%%time
reload(clk)
ni =2
cloaked_t_final, t_cloaked_rpt_il_df, t_cloaked_rpt_changeL_df = clk.cloaking_traj(ni, strava_seg_poi_removed_length, rank_clustered_stppts_27700, [2, 4, 5, 10], 95, [range(100,151), range(200,301), range(400,501)], expected_crs = local_crs)
#%%
t_cloaked_rpt_changeL_stats_final = t_cloaked_rpt_changeL_df.groupby(['uid', 'og_cloaking_range', 'siglvl'])['decrease_dist_u_per'].agg(['median', 'min', 'max', 'std']).reset_index()
t_cloaked_rpt_changeL_stats_final
#%%
cloaked_t_rpt_il_stats_final = t_cloaked_rpt_il_df.groupby(['uid', 'og_cloaking_range', 'siglvl'])['il_per_u'].agg(['median', 'min', 'max', 'std']).reset_index()
cloaked_t_rpt_il_stats_final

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
reload(clk)
clk.get_metrics_chart('boxplot', t_cloaked_rpt_changeL_df, traj_collection_tc_pts_27700_length, 'decrease_dist_u_per', 'decrease in in distance travelled', nit=ni, add_median = True)
#%%
clk.get_metrics_chart('violinplot', t_cloaked_rpt_changeL_df, traj_collection_tc_pts_27700_length, 'decrease_dist_u_per', 'decrease in distance travelled', nit=ni)
#%%
reload(clk)
clk.get_metrics_chart('boxplot', t_cloaked_rpt_il_df, traj_collection_tc_pts_27700_length, 'il_per_u', 'information loss', nit=ni, add_median = True)
#%%
clk.get_metrics_chart('violinplot', t_cloaked_rpt_il_df, traj_collection_tc_pts_27700_length, 'il_per_u', 'information loss', nit=ni)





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
