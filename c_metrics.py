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
    print('calculated RoG')

    # (2) get difference in rog
    # merge rog based on uid
    rg_df = tnf_rog.merge(rg_df_c, on='uid')
    rg_df['dif_RoG_km'] = rg_df['c_radius_of_gyration'] - rg_df['nf_radius_of_gyration']
    print('calculated difference in RoG')
    # get dif in percentage
    rg_df['per_change_RoG'] = (rg_df['dif_RoG_km'] / rg_df['nf_radius_of_gyration']) * 100

    return(rg_df)