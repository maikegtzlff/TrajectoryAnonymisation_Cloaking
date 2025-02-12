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




#%% data sample specific
#sample_loc = 'London, United Kingdom'
#sample_loc_dt = 'Europe/London'
sample_loc = 'Auckland, New Zealand'
sample_loc_dt = 'Pacific/Auckland'
mcp_level = 95
local_crs = 2193
# 2193 for nzgd2000 
# 27700 for OSGB36

#%%
# osm building outlines downloaded from geofabrik
# only 164 MB, crashes kernel when trying to load from Research Drive
#gdf_buildings = gpd.read_file('E:/data/POI/25102024_greater-london-latest-free.shp/gis_osm_buildings_a_free_1.shp')
#gdf_buildings = gpd.read_file('E:/data/POI/Auckland_POI/new-zealand-latest-free.shp/gis_osm_buildings_a_free_1.shp')
# load buildings later. only when needed?

#%% load and manipluate trajectories
#traj_gdf = gpd.read_file('data/Maike_export_240223_London_BritishNationalGrid.gpkg')


#%% load uber media data
%%time
reload(pping)
traj_df = pping.load_UberNear('E:/data/raw_trajectories/topp100users_alltime/maike_test_all.csv')

#%% add missing columnnds
# datetime related columns
traj_df['datetime_gmt'] = pd.to_datetime(traj_df['unix_timestamp'], unit='s')
traj_df['datetime_gmt_tz'] = traj_df['datetime_gmt'].dt.tz_localize('UTC')
traj_df['datetime_loc_tz'] = traj_df['datetime_gmt_tz'].dt.tz_convert(sample_loc_dt)
traj_df['datetime'] = traj_df['datetime_loc_tz']
traj_df['date'] = traj_df['datetime_loc_tz'].dt.date

#distinguish between weekdays and weekends (Saturday=5, Sunday=6)
#traj_df['is_weekend'] = traj_df['datetime'].dt.weekday >= 5

# combine date and uid for trajectory id - one trajectory per user and day
traj_df['tid'] = traj_df['date'].astype(str).str.replace('-', '') + '_' + traj_df['uid']
# add point id to trajectory point
traj_df['point_id'] = traj_df['uid'] + '_' + traj_df['unix_timestamp'].astype(str) 

#%% to gpd
traj_gdf = gpd.GeoDataFrame(traj_df, geometry=gpd.points_from_xy(traj_df['lng'], traj_df['lat']), crs='EPSG:4326')
traj_gdf['lng_4326'] = traj_gdf.geometry.x
traj_gdf['lat_4326'] = traj_gdf.geometry.y

#traj_gdf.dtypes
#%% START PROCESSING DATA
#%% check all required columns are present
pping.check_columns(traj_gdf)

#%% (0) CLIP DATA TO STURDY AREA
traj_gdf = pping.get_clip_studyarea(sample_loc, traj_gdf)

#%% (1) noise filter data and get rog because data is in skomb format already
%%time
reload(pping)
# input lat, lng columns must be in 4326
traj_gdf_nf = pping.get_nf_traj(traj_df)
# 10 minutes
#%%
del traj_df
#%% (2) find active users
# must have a minimum number of points within a certain daily time range
# i.e., 12 points between 8 am and 8pm daily, for at least 14 days (~ 1 point per hour)
traj_gdf_nf_active = pping.get_active_users(traj_gdf_nf)
del traj_gdf_nf

#%% (3) add more info to traj, i.e., total distance travelled by user, median sampling interval, MCP by user 
%%time
reload(pping)
traj_gdf_nf_active_desc = pping.get_traj_descstats(traj_gdf_nf_active, mcp_level, local_crs)
traj_gdf_nf_active_desc['t_l_m'] = traj_gdf_nf_active_desc['t_l_m'].fillna(0)

del traj_gdf_nf_active


#%% (4) create a table with descriptive statistics on data sample
reload(pping)
pping.get_descstats_table(traj_gdf_nf_active_desc, sample_loc)



#%% GET STOP POINTS
import s_stopdetection as stpdt
traj_stop_points, lng_stops_lines, traj_gdf_nf_active_desc_stps = stpdt.get_mpd_stop_points(df=traj_gdf_nf_active_desc, stay_lenght_s=180, stay_diameter_m=65)
print(traj_gdf_nf_active_desc_stps.stop_id.nunique()) # added info on stop segments to 'raw' trajectory
# 9 hours 13 min
#%%
del traj_gdf_nf_active_desc # to save memory

#%% export stops in case VM crashes (50/64GB)
print(type(traj_stop_points))
print(type(lng_stops_lines))
print(type(traj_gdf_nf_active_desc_stps))

#%%
%%time
traj_stop_points.to_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_stop_points.parquet')  
lng_stops_lines.to_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/lng_stops_lines.parquet')  
traj_gdf_nf_active_desc_stps.to_parquet('E:/data/output/top100users_salltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps.parquet')  





#%% REMOVE TRAJECTORY POINST IN PROXIMITY TO HEALTH POIremove trajectory points in proximity to health poi
############## only loading data because main has stopped running ##############
#%% load data
bldng_fttprnt =  gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/gdf_buildings_akl.parquet')
stops_lines = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/lng_stops_lines.parquet')

# trajectory with long stops marked
traj_gdf_nf_active_desc_stps = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps.parquet') 
# add start and end times of stops to stop
stops_times = stops_lines[['tid', 'start_t', 'end_t']].copy()
stops_times.rename(columns={'tid':'stop_id'}, inplace=True)
traj_gdf_nf_active_desc_stps = traj_gdf_nf_active_desc_stps.merge(stops_times, on= 'stop_id', how = 'left')
# get unix timestamp from start and end column
traj_gdf_nf_active_desc_stps['start_t_unix'] = traj_gdf_nf_active_desc_stps['start_t'].astype('int64') // 10**9
traj_gdf_nf_active_desc_stps['end_t_unix'] = traj_gdf_nf_active_desc_stps['end_t'].astype('int64') // 10**9
# look for missing columns for cloaking
# AttributeError: 'GeoDataFrame' object has no attribute 'n_pts_raw'
traj_gdf_nf_active_desc_stps['n_pts_raw'] = traj_gdf_nf_active_desc_stps.groupby('uid')['point_id'].transform(lambda x: x.nunique())
traj_gdf_nf_active_desc_stps.head()

##################################################################################################

#%%
import p_senpoi_time as senpoi
traj_gdf_nf_active_desc_stps_senpts_rmvd, senpts_rmvd_per = senpoi.get_pts_senpoi_rmvd(traj_gdf_nf_active_desc_stps, sample_loc, bldng_fttprnt, stops_lines, expected_crs=local_crs)
print(f'percentage of trajectory points removed due to sensitive POIs: {senpts_rmvd_per}') 

traj_gdf_nf_active_desc_stps = pd.DataFrame()
bldng_fttprnt = pd.DataFrame()
stops_lines = pd.DataFrame()
del traj_gdf_nf_active_desc_stps, bldng_fttprnt, stops_lines
import gc
gc.collect() 

#%% add trajectory length  and rog after removing poi
%%time
reload(pping)
# get traj length for poi removed trajectory
# rename raw columns
raw_columns = ['rog_km', 't_si_sec', 't_l_m', 'u_dist_km', 'u_si_sec_median', 'mcp_geometry', 'u_mcp_area_m2', 'u_mcp_area_km2']
traj_gdf_nf_active_desc_stps_senpts_rmvd.rename(columns={col: col + '_raw' for col in raw_columns}, inplace=True)

traj_gdf_nf_active_desc_stps_senpts_rmvd = pping.get_traj_descstats(traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_level, local_crs)
traj_gdf_nf_active_desc_stps_senpts_rmvd.rename(columns={col: col + '_poi_rmvd' for col in raw_columns}, inplace=True)

print(traj_gdf_nf_active_desc_stps_senpts_rmvd.dtypes)

# get RoG
traj_gdf_nf_active_desc_stps_senpts_rmvd = pping.get_rog(traj_gdf_nf_active_desc_stps_senpts_rmvd)
traj_gdf_nf_active_desc_stps_senpts_rmvd.rename(columns={'rog_km': 'rog_km_poi_removed'}, inplace=True)




#%% CLUSTERING - cluster stop points, and ranking clusters for cloaking
%%time 
traj_stop_points = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_stop_points.parquet') 

import s_clustering as clst
#reload(clst)
rank_clustered_stppts = clst.get_ranked_clusters(traj_stop_points, 0.06, 4)
traj_stop_points = pd.DataFrame()
del traj_stop_points
gc.collect()
# cluster_centroid_ranked # no function is referencing the centroid, no need for get_ranked_clusters to even calcualte the centroids







#%% prep for CLOAKING
# prep data: only one uid column, crs in m
# remove duplicate columns
rank_clustered_stppts = pping.get_crs_projected(rank_clustered_stppts, expected_crs=local_crs)
rank_clustered_stppts['lng'] = rank_clustered_stppts.geometry.x
rank_clustered_stppts['lat'] = rank_clustered_stppts.geometry.y
print('cluster size (# of stop points):\n',rank_clustered_stppts.groupby('cluster_id')['stop_id'].size().reset_index())

rank_clustered_stppts.rename(columns={'uid_x': 'uid'}, inplace=True)
# store clustered stop points, i.e., no noise
l_rank_clustered_stppts = rank_clustered_stppts.stop_id.unique().tolist()
len(l_rank_clustered_stppts)


# add info on clustered stop points to df
#print('all stop points, including noise: ', traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog.stop_id.nunique())
#print('clustered stop points, i.e. no noise: ', len(l_rank_clustered_stppts))
traj_gdf_nf_active_desc_stps_senpts_rmvd['stop_id_clustered'] = np.where(traj_gdf_nf_active_desc_stps_senpts_rmvd['stop_id'].isin(l_rank_clustered_stppts), traj_gdf_nf_active_desc_stps_senpts_rmvd['stop_id'], np.nan)

traj_gdf_nf_active_desc_stps_senpts_rmvd.to_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog_studyarea.parquet')
#traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog.parquet')
#traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog.head()

#%% delete all variables not used in final cloaking function to save memory
import pandas as pd
stops_times = pd.DataFrame()
del stops_times
keep_vars = ['ni', 'traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog', 'rank_clustered_stppts', 'mcp_level', 'expected_crs']
global_vars = list(globals().keys())

for var in global_vars:
    if var not in keep_vars:
        del globals()[var]
        
import gc
gc.collect()




#%% cloaking

#%% repeat cloaking 100 times to look at median information (and other metrics)
%%time
import c_cloaking as clk

ni = 10
cloaked_t_final, t_cloaked_rpt_il_raw_df, t_cloaked_rpt_il_df, t_cloaked_rpt_chngL_raw_df, t_cloaked_rpt_chngMCP_raw_df, t_cloaked_rpt_chngRoG_raw_df, t_cloaked_rpt_JSDduration_df, t_cloaked_rpt_JSDLocNum_df, t_cloaked_rpt_JSDrank_sametop10_df, t_cloaked_rpt_JSDrank_newtop10_df  = clk.cloaking_traj(ni, traj_gdf_nf_active_desc_stps_senpts_rmvd, rank_clustered_stppts, [2, 5, 10], mcp_level, [range(100,151), range(200,301), range(400,501)], expected_crs = local_crs)
# t_cloaked_rpt_chngL_poirmvd_df, t_cloaked_rpt_chngMCP_poirmvd_df, t_cloaked_rpt_chngRoG_poirmvd_df





##########################################
#%% load data and look at one user only
import geopandas as gpd
import pandas as pd
import gc

traj_gdf_nf_active_desc_stps_senpts_rmvd = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps_senpts_rmvd.parquet')
mcp_sigloc_poly = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/mcp_sigloc_poly.parquet')
mcp_sigloc_poly['uid']= mcp_sigloc_poly['cluster_id'].str.split('_').str[0]
rank_clustered_stppts = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/rank_clustered_stppts.parquet')

# reduce data sample, only look at two users
#u = traj_gdf_nf_active_desc_stps_senpts_rmvd[traj_gdf_nf_active_desc_stps_senpts_rmvd['uid']=='800816e9960edd7e4bd41344a2f75141d99068f5']

gc.collect()





#%%
import e_JSD_bins_final_final_final as jsdm
import c_cloaking_jsd_final as clk
import c_mcp_debugging as mcp
import numpy as np
import c_cloaking_MCPcovered as cmcp


def cloaking_jsd_u(r, t_gdf, mcp_sigloc_poly_u, rank_clustered_stppts_u, siglevel, cloaking_dist_range, expected_crs, n_iteration=1000000, dist_increase= 51, max_cloaking_dist=5000,
                   duration_bins = [0,180,300,600,900,1200,1500,1800,2400,3000,3600,7200,10800,14400,21600,28800,36000,43200,50400,57600,64800,72000,86400,np.inf],
                   LocNum_bins = [0,1,2,3,4,5,7,8,9,10,np.inf], 
                   irank_bins = [0,4,10,15,30,45,100,150,250,300,400,500,600,700,800,900,1000,1500,2000,2500,3000,3500,4000,4500,5000,5500,6000,np.inf]):
    # general info to add to output
    u = rank_clustered_stppts_u.uid.unique()[0]
    
    # calculate this only once
    # (a) get metrics for JSD before cloaking 
    # only interested in distinct locations - clusters
    # important: input is ranl_clustered_stpps, not clustered trajectories...
    duration_date_raw, LocNum_raw, irank_raw = jsdm.get_metricsjsd(rank_clustered_stppts_u, 'raw')
    
    
    # (b) cloaking - repeated
    # check crs is projected for all input gdf
    t_gdf = clk.crs_is_projected(t_gdf, projected_crs=expected_crs)
    rank_clustered_stppts_u = clk.crs_is_projected(rank_clustered_stppts_u, projected_crs=expected_crs)

    # repeat from here on

    i_l = []
    duration_jsd_l = []
    LocNum_jsd_l = []
    irank_jsd_l = []

    for i in r:
        print(f'repetition: {i}/{max(r)}')
        # (b.1) get cloaking geometries for user
        sigloc_gdf_siglvl = mcp_sigloc_poly_u[mcp_sigloc_poly_u['rank'] <= siglevel]
        print('getting cloaking geometry')
        #sigloc_gdf_u = clk.get_increased_cloaking_geom(sigloc_gdf_siglvl, cloaking_dist_range, n_iteration, dist_increase, max_cloaking_dist)
        sigloc_gdf_u = cmcp.get_cloaking_geometry_MCPc(sigloc_gdf_siglvl, range(100, 151))

        
        # (b.2) cloaking: delete trajectory point within cloaking areas
        # identify points to remove from trajectory
        points_intersect = gpd.sjoin(t_gdf, sigloc_gdf_u, predicate='intersects') 
        # removing points from trajectory
        cloaked_t = t_gdf[~t_gdf.point_id.isin(points_intersect.point_id.unique())]
       
                # (c) get metrics for JSD after cloaking
        # clusters remaining after cloaking
        clusters_aclkng_u = cloaked_t.dropna(subset=['stop_id_clustered']) # trajectory points remining in clusters
        # interested in stop points remaining after clustering 
        # (are these stop points representing one stop, or a stop segment? might impact accuracy of time spent at location etc)
        clusters_aclkng_u_id =  jsdm.get_cluster_id(rank_clustered_stppts_u, clusters_aclkng_u)
        cid_aclkg = clusters_aclkng_u_id.stop_id_clustered.unique()

        rank_clustered_stppts_acklg = rank_clustered_stppts[rank_clustered_stppts['stop_id'].isin(cid_aclkg)]
        # no clusters left after cloaking?
        if rank_clustered_stppts_acklg.empty:
            # creating a df with info on the user, otherwise NaN
            #duration_date = pd.DataFrame({'uid': [u], 'date': [np.nan], 'cluster_id': [np.nan], 'duration_s_date_raw': [np.nan]})
            #LocNum = pd.DataFrame({'uid':[u], 'date': [np.nan], 'Loc_num_raw': [np.nan]})
            #irank = pd.DataFrame({'uid': [u], 'cluster_id': [np.nan], 'freq_stop_raw': [np.nan]})
            # add 0 for column after
            duration_m = duration_date_raw.copy()
            duration_m['duration_s_date_cloaked'] = 0
            LocNum_m = LocNum_raw.copy()
            LocNum_m['Loc_num_cloaked'] = 0
            irank_m = irank_raw.copy()
            irank_m['freq_stop_cloaked'] = 0
        else:
            # calculate metrics after cloaking
            duration_date, LocNum, irank = jsdm.get_metricsjsd(rank_clustered_stppts_acklg, 'cloaked')

            # (c.1) compare metrics before and after cloaking
            duration_m = jsdm.compare_metricsjsd(duration_date_raw, duration_date, 'duration_s_date_cloaked')
            LocNum_m = jsdm.compare_metricsjsd(LocNum_raw, LocNum, 'Loc_num_cloaked')
            irank_m = jsdm.compare_metricsjsd(irank_raw, irank, 'freq_stop_cloaked')

        # (c.2) calculate JSD
        duration_jsd = jsdm.get_jsd(duration_m, 'duration_s_date_raw', 'duration_s_date_cloaked', duration_bins)
        LocNum_jsd = jsdm.get_jsd(LocNum_m, 'Loc_num_raw', 'Loc_num_cloaked', LocNum_bins)
        irank_jsd = jsdm.get_jsd(irank_m, 'freq_stop_raw', 'freq_stop_cloaked', irank_bins)

        # (d) save metrics
        i_l.append(i)
        duration_jsd_l.append(duration_jsd)
        LocNum_jsd_l.append(LocNum_jsd)
        irank_jsd_l.append(irank_jsd)

    jsd_df = pd.DataFrame({
            'iteration': i_l,
            'duration_jsd': duration_jsd_l,
            'LocNum_jsd': LocNum_jsd_l,
            'irank_jsd': irank_jsd_l
        })
    # adding general info
    jsd_df['uid'] = u
    jsd_df['og_cloaking_range'] = str(cloaking_dist_range)
    jsd_df['u_mcp_level'] = 95
    jsd_df['siglvl'] = siglevel
    jsd_df['cloaking_method'] = jsd_df['og_cloaking_range'] + '_sigloc_' + str(siglevel)

    return (jsd_df)
#%%
#%% test function
reload(cmcp)
mcp_sigloc_poly_u = mcp_sigloc_poly[mcp_sigloc_poly['uid']== u.uid.unique()[0]]
rank_clustered_stppts_u = rank_clustered_stppts[rank_clustered_stppts['uid']== u.uid.unique()[0]]

cloaking_jsd_u(range(1,3), u, mcp_sigloc_poly_u, rank_clustered_stppts_u, 2, range(100,150), expected_crs = 2193)

#%% run function for multiple users
%%time
# test on two users
traj_df = traj_gdf_nf_active_desc_stps_senpts_rmvd[traj_gdf_nf_active_desc_stps_senpts_rmvd['uid'].isin(['800816e9960edd7e4bd41344a2f75141d99068f5', '05001957978e7d64c4c542c191feb5e9d5365a13'])]

# subset trajectory by user
grouped_users = traj_df.groupby('uid')
n_users = traj_df.uid.nunique()
n = 0

jsd_l = []

for uid, user_df in grouped_users:
    n = n + 1
    print(f'cloaking user {uid}, {n}/{n_users}')

    # subset mcp_sigloc_poly and rank_clustered_stppts by user
    mcp_sigloc_poly_u = mcp_sigloc_poly[mcp_sigloc_poly['uid']==uid]
    rank_clustered_stppts_u = rank_clustered_stppts[rank_clustered_stppts['uid']==uid]

    # cloak and calculate JSD
    jsd_df = cloaking_jsd_u(range(1,101), user_df, mcp_sigloc_poly_u, rank_clustered_stppts_u, 2, range(100,151), expected_crs = 2193)
    jsd_l.append(jsd_df)

# write JSD to parquet
jsd_df_final = pd.concat(jsd_l, ignore_index=True)
jsd_df_final.to_parquet('E:/data/output/top100users_alltime_maike_test_all/cloaking/metrics/jsd/jsd_sigloc2_c100150_.parquet')





#%% final function
def get_jsd_cloaked(traj_df, mcp_sigloc_poly, rank_clustered_stppts, cloaking_range, sigloc, iterations_range, local_crs, opath ='E:/data/output/top100users_alltime_maike_test_all/cloaking/metrics/jsd/' ):

    # subset trajectory by user
    grouped_users = traj_df.groupby('uid')
    n_users = traj_df.uid.nunique()
    n = 0

    #jsd_l = []

    for uid, user_df in grouped_users:
        n = n + 1
        print(pd.Timestamp.now())
        print(f'cloaking user {uid}, {n}/{n_users}')

        # subset mcp_sigloc_poly and rank_clustered_stppts by user
        mcp_sigloc_poly_u = mcp_sigloc_poly[mcp_sigloc_poly['uid']==uid]
        rank_clustered_stppts_u = rank_clustered_stppts[rank_clustered_stppts['uid']==uid]

        # cloak and calculate JSD
        jsd_df = cloaking_jsd_u(iterations_range, user_df, mcp_sigloc_poly_u, rank_clustered_stppts_u, sigloc, cloaking_range, expected_crs = local_crs)

        # write JSD to parquet for each user
        cloaking_mthd = f'jsd_sigloc{str(sigloc)}_c{str(cloaking_range)}'.replace(" ", "")
        if not os.path.exists(f'{opath}{cloaking_mthd}'):
            os.makedirs(f'{opath}{cloaking_mthd}')
        print(f'writing to {opath}{cloaking_mthd}/{cloaking_mthd}_{uid}.parquet')
        jsd_df.to_parquet(f'{opath}{cloaking_mthd}/{cloaking_mthd}_{uid}.parquet')
        gc.collect()

#%%
local_crs = 2193
print(pd.Timestamp.now())
get_jsd_cloaked(traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 
                range(100,151), 2, range(1,101), local_crs)
print(pd.Timestamp.now())
gc.collect()
#%%
print(pd.Timestamp.now())
get_jsd_cloaked(traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 
                range(200,301), 2, range(1,101), local_crs)
print(pd.Timestamp.now())
gc.collect()

#%%
print(pd.Timestamp.now())
get_jsd_cloaked(traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 
                range(400,501), 2, range(1,101), local_crs)
print(pd.Timestamp.now())
gc.collect()

#%%
print(pd.Timestamp.now())
get_jsd_cloaked(traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 
                range(400,501), 5, range(1,101), local_crs)
print(pd.Timestamp.now())
gc.collect()

#%% look at user who is causing problems
reload(jsdm)
u = traj_gdf_nf_active_desc_stps_senpts_rmvd[traj_gdf_nf_active_desc_stps_senpts_rmvd['uid']=='34a42d4b37c212d7b8b5b574cc37923e7e32449a']
get_jsd_cloaked(u, mcp_sigloc_poly, rank_clustered_stppts, 
                range(400,501), 5, range(1,101), local_crs)

# duration_date, LocNum, irank = jsdm.get_metricsjsd(rank_clustered_stppts_acklg, 'cloaked')
# irank = u_df.groupby(['uid', 'cluster_id'])['stop_id'].nunique().reset_index().sort_values(by='stop_id', ascending=False).head(10)
# irank_l.append(irank)
# ValueError: No objects to concatenate
# rank_clustered_stppts[rank_clustered_stppts['stop_id'].isin(cid_aclkg)] IS empty
# no clusters left after cloaking
# --> adding a row of NaN to empty df so df is not empty
# worked, but only for two repetitions... empty df again for third iteration
# did not work, df was not empty for first two iterations..
#%% look at raw JSD metrics
rank_clustered_stppts_u = rank_clustered_stppts[rank_clustered_stppts['uid']=='34a42d4b37c212d7b8b5b574cc37923e7e32449a']

duration_date_raw, LocNum_raw, irank_raw = jsdm.get_metricsjsd(rank_clustered_stppts_u, 'raw')


#%% run for remaining users



#%%
print(pd.Timestamp.now())
get_jsd_cloaked(traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 
                range(400,501), 10, range(1,101), local_crs)
print(pd.Timestamp.now())
gc.collect()

#%%
print(pd.Timestamp.now())
get_jsd_cloaked(traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 
                range(100,151), 5, range(1,101), local_crs)
print(pd.Timestamp.now())
gc.collect()

#%%
print(pd.Timestamp.now())
get_jsd_cloaked(traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 
                range(100,151), 10, range(1,101), local_crs)
print(pd.Timestamp.now())
gc.collect()


#%%
print(pd.Timestamp.now())
get_jsd_cloaked(traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 
                range(100,151), 5, range(1,101), local_crs)
print(pd.Timestamp.now())
gc.collect()

#%%
print(pd.Timestamp.now())
get_jsd_cloaked(traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 
                range(200,301), 5, range(1,101), local_crs)
print(pd.Timestamp.now())
gc.collect()

#%%
print(pd.Timestamp.now())
get_jsd_cloaked(traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 
                range(200,301), 10, range(1,101), local_crs)
print(pd.Timestamp.now())
gc.collect()













