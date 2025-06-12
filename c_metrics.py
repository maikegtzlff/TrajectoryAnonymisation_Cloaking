#### functionc for metrics ###
# import libraries
import geopandas as gpd
import shapely
from shapely import Point
import pandas as pd
import math
import random

#radius of gyration for noise filtered trajectories
import skmob
from skmob.measures.individual import radius_of_gyration


#%% information needed for metrics - aka information that must be saved after every loop
# only need to save one version of the cloaked trajectory - per parameter configuration

def get_informationloss(clkd_gdf, raw_gdf):
    # difference in number of trajectory points by user before and after cloaking 
    # (1) get number of trajectory points by user, set this to 100%
    n_pts_u_raw = raw_gdf.groupby(['uid']).size().reset_index(name='n_pts_u_raw')

    # (2) get number of trajectory points by user after cloaking
    n_pts_u_clked = clkd_gdf.groupby(['uid', 'cloaking_method', 'repetition']).size().reset_index(name='n_pts_u_a_clkng')

    # (3) calculate information loss: percentage of points lost (1-2)
    # output: df with uid and information loss, plus info on cloaking method 
    # merge the counts
    counts = pd.merge(n_pts_u_clked, n_pts_u_raw, on='uid')
    counts['n_pts_lst'] = counts['n_pts_u_raw'] - counts['n_pts_u_a_clkng']
    counts['percentage_pts_lst'] = (counts['n_pts_lst'] / counts['n_pts_u_raw']) * 100

    # return information loss
    return(counts)


    
#%% change in Radius of Gyration
def get_change_in_rog_ckld(clkd_gdf, tnf_rog):
    # (1) calculate rog 
    tdf_c = skmob.TrajDataFrame(clkd_gdf, latitude='lat', longitude='lng', datetime='datetime_gmt', user_id='uid')
    rg_df_c = radius_of_gyration(tdf_c)
    rg_df_c.rename(columns={'radius_of_gyration':'c_radius_of_gyration'}, errors='raise', inplace='True')
    #print('calculated RoG')

    # (2) get difference in rog
    # merge rog based on uid
    rg_df = tnf_rog.merge(rg_df_c, on='uid')
    rg_df['dif_RoG_km'] = rg_df['c_radius_of_gyration'] - rg_df['nf_radius_of_gyration']
    #print('calculated difference in RoG')
    # get dif in percentage
    rg_df['per_change_RoG'] = (rg_df['dif_RoG_km'] / rg_df['nf_radius_of_gyration']) * 100

    return(rg_df)

#%% get trajectory length
import movingpandas as mpd

def get_t_length_km(df):
    # remove trajectories with only one point
    tid_n = df.groupby('tid').size().reset_index().rename(columns={0:'n'})
    tid_no1 = tid_n[tid_n['n']>1]
    df_tid_no1 = df[df['tid'].isin(tid_no1.tid.unique())]
    #print('number of tids removed with only one point:', len(df)-len(df_tid_no1))

    # create traj collection
    trajcollection =  mpd.TrajectoryCollection(df_tid_no1, 'tid', t='datetime_gmt', x='lng', y='lat') # crs wgs84 of lat and lng, but traj in EPSG:2193
    #print('number of trajectoires in traj_collection', len(trajcollection))

    # get length 
    t_l_l = []
    for tid in df_tid_no1.tid.unique():
        # get trajectory
        t = trajcollection.get_trajectory(tid)
        # print(t.crs) # EPSG:2193

        if t is not None:
            # get trajectory length in m
            l_m = t.get_length()
            # link trajectory length to tid
            t_l_l.append((tid, l_m ))
        else:
            print(f't of {tid} is NoneType object')
        
    
    # list to df
    t_l_df = pd.DataFrame(t_l_l, columns=['tid', 'traj_length_m'])
    t_l_df['traj_length_km'] = t_l_df['traj_length_m'] / 1000

    # attach trajectory length to df - merge based on tid
    #df_t_l_m = df.merge(t_l_df, on = 'tid', how='outer')

    return(t_l_df)

#%% get change in traj length
def get_change_in_traj_l_km_clked(clked_gdf, tnf_l_km):
    # (1) get trajectory length after cloaking
    c_l_km = get_t_length_km(clked_gdf)
    # (2) get difference in trajectory length
    traj_l_change = c_l_km.merge(tnf_l_km, on='tid', how='inner')
    traj_l_change['dif_traj_l_km'] = traj_l_change['nf_traj_length_km'] - traj_l_change['traj_length_km']
    #print('calculated difference in traj length')
    # get dif in percentage
    traj_l_change['per_change_tid'] = (traj_l_change['dif_traj_l_km'] / traj_l_change['nf_traj_length_km']) * 100
    return(traj_l_change)