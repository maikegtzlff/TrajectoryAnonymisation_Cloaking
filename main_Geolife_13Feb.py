#%% load libraries
import os
os.chdir('D:/')
import numpy as np
import geopandas as gpd
import pandas as pd

from importlib import reload

import c_mcp_debugging as mcp
import c_cloaking_debugging as clk
import gc

#%% load data
local_crs = 4549
#traj_gdf_nf_active_desc_stps_senpts_rmvd = gpd.read_parquet('D:/data/output/preprocessing/traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog_studyarea.parquet')
#traj_gdf_nf_active_desc_stps_senpts_rmvd['uid'] = traj_gdf_nf_active_desc_stps_senpts_rmvd['uid'].astype('object')
rank_clustered_stppts = gpd.read_parquet('D:/data/output/Geolife/preprocessing/rank_clustered_stppts.parquet')
mcp_sigloc_poly = mcp.get_sigloc_mcp(rank_clustered_stppts, mcp_level = 95, expected_crs=local_crs)

mcp_sigloc_poly['length_ll_m'] = mcp_sigloc_poly['length_ll_m'].fillna(0)
mcp_sigloc_poly['uid'] = mcp_sigloc_poly['cluster_id'].str.split('_').str[0]

mcp_sigloc_poly['uid'] = mcp_sigloc_poly['uid'].astype('int64')
rank_clustered_stppts['uid'] = rank_clustered_stppts['uid'].astype('int64')

#only apply cloaking to users with at least one significant location
u_sigloc = rank_clustered_stppts.uid.unique()
traj_gdf_nf_active_desc_stps_senpts_rmvd = traj_gdf_nf_active_desc_stps_senpts_rmvd[traj_gdf_nf_active_desc_stps_senpts_rmvd['uid'].isin(u_sigloc)]


# %%
import e_JSD_bins_final_final_final as jsdm
import c_cloaking_jsd_final as clk
import c_mcp_debugging as mcp
import numpy as np
import c_cloaking_MCPcovered as cmcp
import p_preprocessing as pping
import datetime as dt


def cloaking_jsd_u(r, t_gdf, mcp_sigloc_poly_u, rank_clustered_stppts_u, siglevel, cloaking_dist_range, expected_crs, n_iteration=1000000, dist_increase= 51, max_cloaking_dist=5000,
                   duration_bins = [0,180,300,600,900,1200,1500,1800,2400,3000,3600,7200,10800,14400,21600,28800,36000,43200,50400,57600,64800,72000,86400,np.inf],
                   LocNum_bins = [0,1,2,3,4,5,7,8,9,10,np.inf], 
                   irank_bins = [0,4,10,15,30,45,100,150,250,300,400,500,600,700,800,900,1000,1500,2000,2500,3000,3500,4000,4500,5000,5500,6000,np.inf]):
    # general info to add to output
    u = t_gdf.uid.unique()[0] # applied to one user only
    # because rank_clustered_stppts_u could be empty
    
    # calculate this only once
    # (a) get metrics for JSD before cloaking 
    # only interested in distinct locations - clusters
    # important: input is ranl_clustered_stpps, not clustered trajectories...
    print(len(rank_clustered_stppts_u))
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
    il_l = []
    dist_l = []
    rog_l = []
    umcp_l = []

    c = []
    for i in r:
        print(f'repetition: {i}/{max(r)}')
        # (b.1) get cloaking geometries for user
        sigloc_gdf_siglvl = mcp_sigloc_poly_u[mcp_sigloc_poly_u['rank'] <= siglevel]
        print('getting cloaking geometry')
        #sigloc_gdf_u = clk.get_increased_cloaking_geom(sigloc_gdf_siglvl, cloaking_dist_range, n_iteration, dist_increase, max_cloaking_dist)
        # debugging
        print('debugging')
        print('len sigloc_gdf_siglvl', len(sigloc_gdf_siglvl))
        sigloc_gdf_u = cmcp.get_cloaking_geometry_MCPc(sigloc_gdf_siglvl, range(100, 151))

        
        # (b.2) cloaking: delete trajectory point within cloaking areas
        # identify points to remove from trajectory
        points_intersect = gpd.sjoin(t_gdf, sigloc_gdf_u, predicate='intersects') 
        # removing points from trajectory
        cloaked_t = t_gdf[~t_gdf.point_id.isin(points_intersect.point_id.unique())]
        c.append(cloaked_t)
    
        # (c) get metrics for JSD after cloaking
        # clusters remaining after cloaking
        clusters_aclkng_u = cloaked_t.dropna(subset=['stop_id_clustered']) # trajectory points remining in clusters
        # interested in stop points remaining after clustering 
        # (are these stop points representing one stop, or a stop segment? might impact accuracy of time spent at location etc)
        clusters_aclkng_u_id =  jsdm.get_cluster_id(rank_clustered_stppts_u, clusters_aclkng_u)
        cid_aclkg = clusters_aclkng_u_id.stop_id_clustered.unique()

        rank_clustered_stppts_acklg = rank_clustered_stppts[rank_clustered_stppts['stop_id'].isin(cid_aclkg)]
        # no clusters left after cloaking?
        print(len(rank_clustered_stppts_acklg))
        if rank_clustered_stppts_acklg.empty:
            print('no clusters left after cloaking')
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

        # (c.3) save JSD metrics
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

    #CHANGE BASED METRICS - NEW
    #  (d) change based metrics - cloaked trajectory (cloaked_t), not clusters only
        # (d.1) information loss
        #il = cloaked_t.point_id.nunqiue()

        # (d.2) change in size of 95% MCP
        
        # (d.3) change in Radius of Gyration
        
        # (d.4) decrease in total distance recorded by user

        #il_l.append(il)
        #dist_l.append()
        #rog_l.append()
        #umcp_l.append()
    # (c) calculate and store metrics
    # get desc statistics after cloaking
    print(f'{pd.Timestamp.now()}: getting desc stats after cloaking')
    c_gpd = pd.concat(c)
    clkd_traj_desc = pping.get_traj_descstats(c_gpd, 95, expected_crs)
    # check trajectory length
    if clkd_traj_desc['t_l_m'].isna().any():
        clkd_traj_desc['t_l_m'] = np.where(clkd_traj_desc['t_l_m'].isna() & (clkd_traj_desc['tid_n_point_id'] == 1), 0, clkd_traj_desc['t_l_m'])
        if clkd_traj_desc['t_l_m'].isna().any():
            #test = clkd_traj_desc[clkd_traj_desc['t_l_m'].isna()]
            #print(test[['tid', 't_l_m', 't_l_m_raw', 'tid_n_point_id']])
            raise ValueError('t_l_m has nan, should have been replaced with 0')
    
    print(f'{pd.Timestamp.now()}: getting rog after cloaking')
    clkd_traj_desc = pping.get_rog(clkd_traj_desc) # in main calculated while noise filtering data
 
    print(f'{pd.Timestamp.now()}: calculating change')

    
    # calculate change in these metrics
    clkd_traj_desc['t_l_m_chng_per'] = round(((clkd_traj_desc['t_l_m'] - clkd_traj_desc['t_l_m_raw']) / clkd_traj_desc['t_l_m_raw']) * 100, 2)
    # trajectory length 0 before and after: change na or 0?
    #clkd_traj_desc['t_l_m_chng_per'] = np.where((clkd_traj_desc['t_l_m_chng_per'].isna()) & (clkd_traj_desc['t_l_m'] == 0) & (clkd_traj_desc['t_l_m_raw'] == 0), 0, clkd_traj_desc['t_l_m_chng_per'])
    #clkd_traj_desc['u_dist_km_chng_per'] = round(((clkd_traj_desc['u_dist_km'] - clkd_traj_desc['u_dist_km_raw']) / clkd_traj_desc['u_dist_km_raw']) * 100, 2)
    clkd_traj_desc['u_dist_km_chng_per'] = round(((clkd_traj_desc['u_dist_km_y'] - clkd_traj_desc['u_dist_km_x']) / clkd_traj_desc['u_dist_km_x']) * 100, 2) # _x = _raw
    clkd_traj_desc['u_mcp_area_m2_chng_per'] = round(((clkd_traj_desc['u_mcp_area_m2'] - clkd_traj_desc['u_mcp_area_m2_raw']) / clkd_traj_desc['u_mcp_area_m2_raw']) * 100, 2)
    #clkd_traj_desc['u_mcp_area_km2_raw_chng_per'] = round(((clkd_traj_desc['u_mcp_area_km2'] - clkd_traj_desc['u_mcp_area_km2_raw']) / clkd_traj_desc['u_mcp_area_km2_raw']) * 100, 2) # returns inf values
    #clkd_traj_desc['n_pts_chng_per'] = round(((clkd_traj_desc['n_pts'] - clkd_traj_desc['n_pts_raw']) / clkd_traj_desc['n_pts_raw']) * 100, 2) # no 'n_pts'
    #clkd_traj_desc['uid_n_point_id_chng_per'] = round(((clkd_traj_desc['uid_n_point_id'] - clkd_traj_desc['uid_n_point_id_raw']) / clkd_traj_desc['uid_n_point_id_raw']) * 100, 2)
    # X and y instead
    clkd_traj_desc['uid_n_point_id_chng_per'] = round(((clkd_traj_desc['uid_n_point_id_y'] - clkd_traj_desc['uid_n_point_id_x']) / clkd_traj_desc['uid_n_point_id_x']) * 100, 2)
    clkd_traj_desc['tid_n_point_id_chng_per'] = round(((clkd_traj_desc['tid_n_point_id_y'] - clkd_traj_desc['tid_n_point_id_x']) / clkd_traj_desc['tid_n_point_id_x']) * 100, 2)
    clkd_traj_desc['rog_km_raw_chng_per'] = round(((clkd_traj_desc['rog_km_y'] - clkd_traj_desc['rog_km_x']) / clkd_traj_desc['rog_km_x']) * 100, 2)

    # only store change in these metrics, i.e. unique vales per user / per tid for information loss and trajectory length
    # only keep columns of interest: uid/tid + metric, no info on trajectory itself

    # metrics by tid
    #clkd_traj_desc_m_tid = clkd_traj_desc[['uid', 'tid', 't_l_m', 't_l_m_raw', 't_l_m_chng_per', 'tid_n_point_id', 'tid_n_point_id_raw', 'tid_n_point_id_chng_per']].copy()
    #clkd_traj_desc_m_tid.drop_duplicates(subset=['tid'], inplace=True)


    # metrics by uid
    # change in: total distance travelled by user, mcp area of user, number of trajectry points by user, and rog
    # would be interesting to see the numbers, i.e., before and after cloaking, not the change
    #clkd_traj_desc_m_uid = clkd_traj_desc[['uid', 'u_dist_km_chng_per', 'u_mcp_area_m2_chng_per', 'uid_n_point_id_chng_per', 'rog_km_raw_chng_per']].copy()
    clkd_traj_desc.columns = [col.replace('_x', '_raw').replace('_y', '') for col in clkd_traj_desc.columns]   
    clkd_traj_desc_m_uid = clkd_traj_desc[['uid', 
                                           'u_dist_km', 'u_dist_km_raw', 'u_dist_km_chng_per', 
                                           'u_mcp_area_m2', 'u_mcp_area_m2_raw', 'u_mcp_area_m2_chng_per', 
                                           'uid_n_point_id', 'uid_n_point_id_raw', 'uid_n_point_id_chng_per',
                                           'rog_km', 'rog_km_raw', 'rog_km_raw_chng_per']].copy()
    clkd_traj_desc_m_uid.drop_duplicates(subset=['uid'], inplace=True)
    # join jsd metrics
    clkd_traj_desc_m_uid = clkd_traj_desc_m_uid.merge(jsd_df, on='uid', how='left')


    cloaked_traj_l_u_df = pd.DataFrame()
    del cloaked_traj_l_u_df
        #return tid_mcp_l_u, clkd_traj_desc_m_uid, clkd_traj_desc_m_tid
        #return clkd_traj_desc_m_uid, clkd_traj_desc_m_tid
        # add info on repeated cloaking
    clkd_traj_desc_m_uid['repeated_cloaking'] = r
    #clkd_traj_desc_m_tid['repeated_cloaking'] = r

    gc.collect()

    return (clkd_traj_desc_m_uid)


#%% read each user individually
from pathlib import Path

def get_metrics_cloaked_u(mcp_sigloc_poly, rank_clustered_stppts, cloaking_range, sigloc, iterations_range, local_crs, traj_path = 'D:/data/output/preprocessing/traj_byUser', opath ='D:/data/output/Geolife/cloaking/metrics/jsd/'):

    # open trajectory file for each user
    traj_path = Path(traj_path)
    n = 0
    n_users = sum(1 for f in traj_path.iterdir() if f.is_file() and f.suffix == '.parquet')

    for file_path in traj_path.iterdir():
        if file_path.is_file() and file_path.suffix == '.parquet':

            #print(f'processing {file_path.name}')
            # read parquet file into a gpd df
            user_df = gpd.read_parquet(file_path)  
            # to align with dtype of mcp and stop points
            user_df['uid'] = user_df['uid'].astype('object')
            uid = user_df.uid.unique()[0]

            # get mcp poly and ranked stppts per user
            mcp_sigloc_poly_u = mcp_sigloc_poly[mcp_sigloc_poly['uid']==uid]
            rank_clustered_stppts_u = rank_clustered_stppts[rank_clustered_stppts['uid']==uid]

            n = n + 1
            print(pd.Timestamp.now())
            print(f'cloaking user {uid}, {n}/{n_users}')
            metrics_df_u = cloaking_jsd_u(iterations_range, user_df, mcp_sigloc_poly_u, rank_clustered_stppts_u, sigloc, cloaking_range, expected_crs = local_crs)

            # write metrics to parquet for each user
            cloaking_mthd = f'jsd_sigloc{str(sigloc)}_c{str(cloaking_range)}'.replace(" ", "")
            if not os.path.exists(f'{opath}{cloaking_mthd}'):
                os.makedirs(f'{opath}{cloaking_mthd}')
            print(f'writing to {opath}{cloaking_mthd}/{cloaking_mthd}_{uid}.parquet')
            metrics_df_u.to_parquet(f'{opath}{cloaking_mthd}/{cloaking_mthd}_{uid}.parquet')


#%% final function
def get_jsd_cloaked(traj_df, mcp_sigloc_poly, rank_clustered_stppts, cloaking_range, sigloc, iterations_range, local_crs, opath ='D:/data/output/Geolife/cloaking/metrics/jsd/' ):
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
        metrics_df_u = cloaking_jsd_u(iterations_range, user_df, mcp_sigloc_poly_u, rank_clustered_stppts_u, sigloc, cloaking_range, expected_crs = local_crs)

        # write metrics to parquet for each user
        cloaking_mthd = f'jsd_sigloc{str(sigloc)}_c{str(cloaking_range)}'.replace(" ", "")
        if not os.path.exists(f'{opath}{cloaking_mthd}'):
            os.makedirs(f'{opath}{cloaking_mthd}')
        print(f'writing to {opath}{cloaking_mthd}/{cloaking_mthd}_{uid}.parquet')
        metrics_df_u.to_parquet(f'{opath}{cloaking_mthd}/{cloaking_mthd}_{uid}.parquet')

    
        metrics_df_u = pd.DataFrame()
        gc.collect()
        

#%% re-calculated JSd
reload(cmcp)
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

#%% look at a cloked user to see how chnage based metrics should be calculated
u = traj_gdf_nf_active_desc_stps_senpts_rmvd[traj_gdf_nf_active_desc_stps_senpts_rmvd['uid']==0]
uc = cloaking_jsd_u(range(1,2), u, mcp_sigloc_poly, rank_clustered_stppts, 2, range(200,300), local_crs)
uc[0].head()
#%% columns after cloaking
uc[0].columns
#['elevation', 'datetime_gmt', 'uid', 'accuracy', 'lng_4326', 'lat_4326',
#       'datetime_gmt_tz', 'datetime_loc_tz', 'datetime', 'date', 'tid',
#       'unix_timestamp', 'point_id', 'geometry', 'rog_km', 'hour', 't_si_sec',
#       't_l_m', 'u_dist_km', 'u_si_sec_median', 'mcp_geometry', 'u_mcp_level',
#       'u_mcp_area_m2', 'u_mcp_area_km2', 'uid_n_point_id', 'tid_n_point_id',
#       'stop_id', 'start_t', 'end_t', 'start_t_unix', 'end_t_unix',
#       'n_pts_raw', 'stop_sensitive_poi', 'stop_start_5_min',
#      'timestamp_in_range', 'stop_id_clustered']

#%% complete cloaking
# try on smaller sample
#reload(pping)
u = traj_gdf_nf_active_desc_stps_senpts_rmvd[traj_gdf_nf_active_desc_stps_senpts_rmvd['uid'].isin([0,1])]
print(pd.Timestamp.now())
get_jsd_cloaked(u, mcp_sigloc_poly, rank_clustered_stppts, 
                range(200,301), 5, range(1,3), local_crs)
print(pd.Timestamp.now())
gc.collect()
# %%
# running into problems when calculating cgange, t_l_m_raw is missing
u.columns
# %%
test = pd.read_parquet('D:/data/output/Geolife/cloaking/metrics/jsd/jsd_sigloc5_crange(200,301)/jsd_sigloc5_crange(200,301)_0.parquet')
#%%
test
# %% RUN CLOAKING FOR ALL USERS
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



#%%
print(pd.Timestamp.now())
get_jsd_cloaked(traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_sigloc_poly, rank_clustered_stppts, 
                range(100,151), 5, range(1,101), local_crs)
print(pd.Timestamp.now())
gc.collect()


#%% only look at one third of the users (running out of RAM)
#traj_gdf_nf_active_desc_stps_senpts_rmvd.uid.unique()
traj_gdf_nf_active_desc_stps_senpts_rmvd = traj_gdf_nf_active_desc_stps_senpts_rmvd[traj_gdf_nf_active_desc_stps_senpts_rmvd['uid'].isin([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 22, 23, 24, 25, 26, 28, 29, 30, 34, 35, 36, 37, 38, 39, 40])]
#u_sub2 = traj_gdf_nf_active_desc_stps_senpts_rmvd[traj_gdf_nf_active_desc_stps_senpts_rmvd['uid'].isin([41, 42, 43, 44, 46, 50, 51, 52, 55, 62, 64, 65, 67, 68, 71, 73, 74, 78, 81, 82, 83, 84, 85, 88, 89, 91, 92, 95, 96, 97, 101, 103, 104])]
#u_sub3 = traj_gdf_nf_active_desc_stps_senpts_rmvd[traj_gdf_nf_active_desc_stps_senpts_rmvd['uid'].isin([111, 112, 113, 115, 119, 125, 126, 128, 131, 134, 140, 141, 142, 144, 147, 153, 154, 155, 163, 165, 167, 168, 174, 179])]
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




#%% above kept crushing because of ram before cloaking 3rd user
# remove users from directory that have no significant lcoations
traj_gdf_nf_active_desc_stps_senpts_rmvd = gpd.read_parquet('D:/data/output/preprocessing/traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog_studyarea.parquet')
traj_gdf_nf_active_desc_stps_senpts_rmvd['uid'] = traj_gdf_nf_active_desc_stps_senpts_rmvd['uid'].astype('object')
#%% get user ids with no signifcant location
#traj_gdf_nf_active_desc_stps_senpts_rmvd = traj_gdf_nf_active_desc_stps_senpts_rmvd[~traj_gdf_nf_active_desc_stps_senpts_rmvd['uid'].isin(u_sigloc)]
traj_gdf_nf_active_desc_stps_senpts_rmvd.uid.unique()
# users without isgnificant lcoations array([56, 79, 102, 114, 169], dtype=object) # users are not in that folder anyway
#%% now reading in eauch user sperately

print(pd.Timestamp.now())
get_metrics_cloaked_u(mcp_sigloc_poly, rank_clustered_stppts,
                      range(400,501), 10, range(1,101), local_crs)
print(pd.Timestamp.now())
gc.collect()


#%%
print(pd.Timestamp.now())
get_metrics_cloaked_u(mcp_sigloc_poly, rank_clustered_stppts,
                range(100,151), 10, range(1,101), local_crs)
print(pd.Timestamp.now())
gc.collect()