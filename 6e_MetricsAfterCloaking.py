#%% load libraries and data
import pandas as pd
import numpy as np
import geopandas as gpd
import shapely as shp
import matplotlib.pyplot as plt
import datetime

import movingpandas as mpd
mpd.show_versions()

from geopandas import GeoDataFrame, read_file
from shapely.geometry import Point, LineString, Polygon
from datetime import datetime, timedelta

import warnings
warnings.filterwarnings('ignore')




#%% read data
os.chdir('H:/DataProcessing/MovementAnonymisation/')

# raw trajectory data
t = pd.read_csv('Output_041223/trajectories/trajectories_with_sigloc/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc.csv')

# cloaked trajectories
cloaked_t2_b200 = pd.read_csv('Output_291123/Output_Cloaking/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_t2_b200.csv')
print(cloaked_t2_b200.tid.nunique()) # 646
cloaked_t2_b200.head()


#%%  function to calculate information loss by user id/ trajectory id
def get_informationloss(raw_df, cloaked_df, id, cloaking_method):
    # count number of trajectory points by tid/uid for raw trajectory
    t_count_id = raw_df.groupby([id])['nzl'].count().reset_index()
    t_count_id.rename(columns={'nzl': 'n_raw'}, inplace=True)

    # count number of trajectory points by tid/uid for cloaked trajectory
    cloaked_count_id = cloaked_df.groupby([id])['nzl'].count().reset_index()
    cloaked_count_id.rename(columns={'nzl': 'n_aftercloaking'}, inplace=True)

    # merge point counts and calculate number of points lost
    il_cloaked = t_count_id.merge(cloaked_count_id, how='outer')
    il_cloaked['method'] = cloaking_method
    il_cloaked['diff_n_points'] = (il_cloaked['n_raw'] - il_cloaked['n_aftercloaking'])*-1
    il_cloaked['informationloss_per'] = (100/il_cloaked['n_raw'])*il_cloaked['diff_n_points']
    il_cloaked['informationloss_based_on'] = id
    # replace NaN with 100% information loss as trajectory does not exit anymore after cloaking
    il_cloaked.informationloss_per = il_cloaked.informationloss_per.fillna(-100)
    
    print('cloaking method: ', cloaking_method)
    print('information loss by ', id)
    print('maximum: ', round(il_cloaked.informationloss_per.min(),2))
    print('median: ', round(il_cloaked.informationloss_per.median(),2))
    print('minimum: ', round(il_cloaked.informationloss_per.max(),2))
    print('standard deviation: ', round(il_cloaked.informationloss_per.std(),2))

    return(il_cloaked)
    
#%%
il_tid_c_t2_b200 = get_informationloss(t, cloaked_t2_b200, 'tid', 'cloaked_t2_b200')

#%%
il_uid_c_t2_b200 = get_informationloss(t, cloaked_t2_b200, 'uid', 'cloaked_t2_b200')


#%%
#%% basic scatter plot trajectory length vs change in trajectory length
# independent variable on x axis
# dependent variable on y axis
def get_scatter(df, x, y, xlabel, ylabel, title, alpha=0.3):
    plt.scatter(df[x], df[y], alpha=alpha)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.title(title)
    plt.gca().invert_yaxis() # invert y axis
    plt.show() # the shorther the trajectory the bigger the change in trajectory length after cloaking


#%%
get_scatter(il_tid_c_t2_b200, 'n_raw', 'informationloss_per', 'Number of trajectory points by trajectoy', 'information loss (%)', 'Cloaking top 2 significant locations, 200m obfuscation radius')
#%%
get_scatter(il_uid_c_t2_b200, 'n_raw', 'informationloss_per', 'Number of trajectory points by user', 'information loss (%)', 'Cloaking top 2 significant locations, 200m obfuscation radius')





#%% 
def get_trajectorylength(cloaked_df, cloaking_method):
    # load data into movingpandas format
    traj_collection = mpd.TrajectoryCollection(cloaked_df, 'tid', t='datetime_akl_tz', x='lng', y='lat')
    # crs='epsg:4326' default
    print(len(traj_collection)) # number of trajectories

    # get sampling interval and trajectory length after cloaking
    traj_collection_l = [] # empty list

    for traj in traj_collection:
        tid = traj.df.tid.unique()[0]
        # "computed as the median time difference between consecutice rows in th the trajectory's df"
        # same result as t.df.timedelta.median()
        t_si = traj.get_sampling_interval()
        # "Length is calculated using CRS units, except if the CRS is geographic (e.g. EPSG:4326 WGS84) then length is calculated in meters."
        #print(traj.crs) # epsg:4326 -> length in m
        t_l_m = traj.get_length()
        traj_collection_l.append((tid, t_si, t_l_m )) # save trajectory sampling interval and length to list
    traj_collection_df = pd.DataFrame(traj_collection_l, columns=['tid', 't_si_ac' , 't_l_m_ac'])
    # tidy up df
    traj_collection_df['traj_sampling_s_ac'] = traj_collection_df['t_si_ac'] /np.timedelta64(1,'s') # sampling interval to seconds
    traj_collection_df['traj_length_km_ac'] = traj_collection_df['t_l_m_ac'] / 1000 # trajectory length to km
    # add sampling rate and trajectory length info to df
    cloaked_df_si_tl = cloaked_df.merge(traj_collection_df, left_on='tid', right_on='tid')

    # calculate difference in trajectory length
    cloaked_df_si_tl['dif_traj_length_km'] = (cloaked_df_si_tl['traj_length_km'] - cloaked_df_si_tl['traj_length_km_ac'])*-1
    cloaked_df_si_tl['dif_traj_length_km_per'] = (100/cloaked_df_si_tl['traj_length_km']) * cloaked_df_si_tl['dif_traj_length_km']
    cloaked_df_si_tl['method']= cloaking_method
    # only interetsed in tid, as trajectory length is measured by tid
    cloaked_df_si_tl_tid = cloaked_df_si_tl.drop_duplicates(subset='tid')
    # reduce df size
    cloaked_df_si_tl_tid_df = cloaked_df_si_tl_tid[['uid', 'tid', 'traj_sampling_s', 'traj_length_km', 'traj_length_km_ac', 'dif_traj_length_km', 'dif_traj_length_km_per', 'method']].copy()
    cloaked_df_si_tl_tid_df['dif_based_on'] = 'tid'

    print(cloaking_method)
    print('change in trajectory length:')
    print('difference based on trajectory id')
    print('maximum:', round(cloaked_df_si_tl_tid_df.dif_traj_length_km_per.min(),2))
    print('median: ', round(cloaked_df_si_tl_tid_df.dif_traj_length_km_per.median(),2))
    print('minimum: ', round(cloaked_df_si_tl_tid_df.dif_traj_length_km_per.max(),2))
    print('standard deviation:', round(cloaked_df_si_tl_tid_df.dif_traj_length_km_per.std(),2))


    return(cloaked_df_si_tl_tid_df)
    
#%%
tl = get_trajectorylength(cloaked_t2_b200, 'cloaked_t2_b200')
tl

#%%
get_scatter(tl, 'traj_length_km', 'dif_traj_length_km_per', 'trajectory length (km)', 'change in trajectory length (%)', 'Cloaking top 2 significant locations, 200m obfuscation radius')


#%% trajectory length by user
# sum up length of all trips
def get_tl_change_u(df, cloaking_method):
    tl_u = tl.groupby(['uid'])['traj_length_km', 'traj_length_km_ac'].sum().reset_index()
    tl_u['dif_traj_length_km_u']= (tl_u['traj_length_km'] - tl_u['traj_length_km_ac'])*-1
    tl_u['dif_traj_length_km_u_per'] = (100/tl_u['traj_length_km'])*tl_u['dif_traj_length_km_u']
    tl_u['dif_based_on'] = 'uid'
    tl_u['method']= cloaking_method

    print(cloaking_method)
    print('change in trajectory length by user:')
    print('maximum:', round(tl_u.dif_traj_length_km_u_per.min(),2), '%')
    print('median: ', round(tl_u.dif_traj_length_km_u_per.median(),2), '%')
    print('minimum: ', round(tl_u.dif_traj_length_km_u_per.max(),2), '%')
    print('standard deviation:', round(tl_u.dif_traj_length_km_u_per.std(),2))

    return(tl_u)
#%%
get_tl_change_u(tl, 'cloaked_t2_b200')


#%% radius of gyration