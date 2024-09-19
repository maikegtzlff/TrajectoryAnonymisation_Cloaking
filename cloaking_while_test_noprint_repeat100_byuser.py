#%% 
#import gc
#gc.enable()
#%% 
import numpy as np
import geopandas as gpd
import shapely
from shapely import Point
import pandas as pd
import math
import random

from typing import Literal

import warnings
warnings.filterwarnings("ignore")
#warnings.filterwarnings("default")

#%% 
import c_cloaking_functions as clk
import c_metrics as cmetrcs
#%%
from importlib import reload
reload(clk)
reload(cmetrcs)


#%% reading files from
# set wd
# reading files from 
# os.chdir('D:/DataProcessing/CloakingTrajectories/')

# writing files to
os.chdir('E:/DataProcessing/CloakingTrajectories/')


#%% load data - input for cloaking
#%% noise filtered trajectories
%%time
traj_df_nf_a = pd.read_csv('D:/DataProcessing/CloakingTrajectories/output/UberNear/preprocessing/280824_230524_150524_maike_test_all_noisefiltered_droppedDuplicatesUidLatLngUnix.csv')
traj_gdf_nf_a = gpd.GeoDataFrame(traj_df_nf_a, geometry = gpd.points_from_xy(traj_df_nf_a.lng, traj_df_nf_a.lat), crs='EPSG:4326') 
traj_gdf_nf_a_2193 = traj_gdf_nf_a.to_crs(2193)
traj_gdf_nf_a_2193.crs

del traj_df_nf_a
del traj_gdf_nf_a
# 14.69/64 GB
#%% columns to remove to reduce memory usage?
traj_gdf_nf_a_2193.head()
traj_gdf_nf_a_2193.drop(['date', 'hour', 's_to_previous_point'], axis=1, inplace=True)
# 14.4GB/64GB


#%% ranked clusteres of stopped
c_dist_stp_r10 = pd.read_csv('D:/DataProcessing/CloakingTrajectories/output/UberNear/displacement/mcp/c_dist_stp_r10.csv')
c_dist_stp_r10 = gpd.GeoDataFrame(c_dist_stp_r10, geometry = gpd.points_from_xy(c_dist_stp_r10.lng_2193, c_dist_stp_r10.lat_2193), crs='EPSG:2193') 
#%% columns to remove to reduce memory usage?
c_dist_stp_r10.head()
# only interested in rank and geometry?
# used to drop duplicates and remove columns in get_cloaked_traj_final function, can also drop them now to reduce memory
# drop duplicate clusters, only interested in one point represneting the cluster centroid and rank
c_dist_stp_r10 = c_dist_stp_r10.drop_duplicates(subset=['cluster_id'])
# remove columns linked to individual stop points
c_dist_stp_r10.drop(columns=['stop_id', 'geometry_stoppoint', 'start_time', 'end_time','traj_id', 'duration_s', 'lng', 'lat', 'cluster', 'lng_2193', 'lat_2193'], inplace=True)
# RAM usage stays the same

#%% MCP (90,95, or 99%)
# 95% MCP
mcp95_gdf = gpd.read_file('D:/DataProcessing/CloakingTrajectories/output/UberNear/displacement/mcp/sfdf_cp_2.gpkg')
mcp95_gdf['centroid_type']='95mcp_centroid'

print(mcp95_gdf.crs)
print(mcp95_gdf.geometry)
# look at number of clusters
print(len(c_dist_stp_r10)) # 840
print(mcp95_gdf.id.nunique()) # 828, lost some clusters because minimum number of points was not met *i.e.,at least 5 points
# same RAM usage as before (14.44GB)
# columns to remove to reduce memory usage? - none


#%% radius of gyration for noise filtered trajectories
# traj_gdf_nf_a_2193_r = traj_gdf_nf_a_2193[['uid', 'lat', 'lng', 'datetime_gmt']].copy()
# del traj_gdf_nf_a_2193
# tdf = skmob.TrajDataFrame(traj_gdf_nf_a_2193_r, latitude='lat', longitude='lng', datetime='datetime_gmt', user_id='uid')
# del traj_gdf_nf_a_2193_r
# get rog
# rg_df = radius_of_gyration(tdf)
# prep for merge: rename rog column
# rg_df.rename(columns={'radius_of_gyration':'nf_radius_of_gyration'}, errors='raise', inplace='True')
# rg_df

#import fastparquet
#rg_df.to_parquet('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after100r/metrics/RoG_280824_230524_150524_maike_test_all_noisefiltered_droppedDuplicatesUidLatLngUnix.parquet', engine='fastparquet')
#rg_df.to_csv('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after100r/metrics/RoG_280824_230524_150524_maike_test_all_noisefiltered_droppedDuplicatesUidLatLngUnix.csv', index=False)

rg_df = pd.read_csv('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after100r/metrics/RoG_280824_230524_150524_maike_test_all_noisefiltered_droppedDuplicatesUidLatLngUnix.csv')
rg_df.head() # uid and radius of gyration
# same RAM - 14.4GB


#%% get trajectory length before cloaking -15 min
%%time
tid_l_df = cmetrcs.get_t_length_km(traj_gdf_nf_a_2193)
# AttributeError: 'NoneType' object has no attribute 'get_length'
# number of tids removed with only one point: 308
#t of 20201031_0d105d8c884c653542c76c25aee0bcf4dd040e7e is NoneType object
#t of 20190317_0d5010abd3d6f0bcd8cee8c66cb58784af4357a1 is NoneType object
#t of 20190317_39cefe17d9a11d21fd520cbd981ad1aa6c06073c is NoneType object
#t of 20200904_39cefe17d9a11d21fd520cbd981ad1aa6c06073c is NoneType object
#t of 20200716_7b7528151b18b954003452674cd3c425d97f92a1 is NoneType object
#t of 20200725_7b7528151b18b954003452674cd3c425d97f92a1 is NoneType object
#t of 20200529_8f29e572ab4bd4bd15ee2cdc88b56f0cd76d5f31 is NoneType object
#t of 20200608_8f29e572ab4bd4bd15ee2cdc88b56f0cd76d5f31 is NoneType object
#t of 20200726_8f29e572ab4bd4bd15ee2cdc88b56f0cd76d5f31 is NoneType object
#t of 20200807_8f29e572ab4bd4bd15ee2cdc88b56f0cd76d5f31 is NoneType object
#t of 20191126_c7dfe90dfb3a094f5a0b1550eae8d6df8b07335b is NoneType object
#t of 20200929_f6384b2a85a3248a47853cfbc554efdaac8fc9a2 is NoneType object


print('traj with length:', len(tid_l_df))
print('number of traj: ', traj_gdf_nf_a_2193.tid.nunique())
print('number of tid without length: ', traj_gdf_nf_a_2193.tid.nunique() - len(tid_l_df))
# 320 = 308 with only one traj pint plus 12 which are none

tid_l_df.rename(columns={'traj_length_km': 'nf_traj_length_km', 'traj_length_m': 'nf_traj_length_m'}, inplace=True)
tid_l_df.head()
#%%
tid_l_df.to_csv('output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after100r/metrics/traj_gdf_nf_a_2193_tid_l_km.csv', index=False)

#%%
tid_l_df = pd.read_csv('output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after100r/metrics/traj_gdf_nf_a_2193_tid_l_km.csv')
tid_l_df.head() 
#%%


#%%
#############################################
########## repeat cloaking 100 times ########
### only interested in cloaked trajectory ###
#############################################

#%% look at one user only
# noise filtered trajectories
# pick random user
u_random = np.random.choice(traj_gdf_nf_a_2193['uid'])
print(u_random)

# subset nf trajectories for user
traj_gdf_nf_a_2193_u_random = traj_gdf_nf_a_2193[traj_gdf_nf_a_2193['uid'] == u_random]
# subset ranked clusters for user
c_dist_stp_r10_u_random = c_dist_stp_r10[c_dist_stp_r10['uid'] == u_random]

del c_dist_stp_r10
del traj_gdf_nf_a_2193
del u_random
# 5.7GB/64GB instead of 14.48GB

#%% cloaking range 200 to 300m , all significance level (i.e., up to 2, up to 4, up to 5, up to 10)

# clking_repetition = range(10)
# siglevel_l = [2, 4, 5, 10]
# clking_range = range(200,301)


def get_cloaking_metrics(traj_u, c_dist_stp_r10_u, mcp95_gdf, clking_range, rg_df, tid_l_df, clking_repetition = range(100), siglevel_l = [2, 4, 5, 10]):
    t_cloaked_95mcp_l = []
    t_cloaked_95mcp_l_il = []
    t_cloaked_95mcp_l_cRoG = []
    t_cloaked_95mcp_l_ctrajlngth = []
    
    for i in clking_repetition:
        #print(f'cloaking round {i}')
        t_cloaked_95mcp = clk.get_cloaked_siglevels_t(traj_u, mcp95_gdf, c_dist_stp_r10_u, clking_range, siglevel = siglevel_l)
        for i_sig in range(len(siglevel_l)):
            t_cloaked_95mcp[i_sig]['repetition'] = i
            
        # calculating information loss for each repetition
        #print('calculating metrics')
        for i_sig in range(len(siglevel_l)):
            # information loss
            il = cmetrcs.get_informationloss(t_cloaked_95mcp[i_sig], traj_u)
            t_cloaked_95mcp_l_il.append(il)
            #print('calculated information loss')
                
            # change in radius of gyration -skmob
            # cloaking function - what columms are needed for output? aim: reduce memory usage
            # for rog - skmob trajectory format:
            t_cloaked_95mcp_r = t_cloaked_95mcp[i_sig][['uid', 'tid','lat', 'lng', 'datetime_gmt']].copy()
            cRoG = cmetrcs.get_change_in_rog_ckld(t_cloaked_95mcp_r, rg_df)
            # add info on sig level
            cRoG['cloaking_method'] = t_cloaked_95mcp[i_sig].cloaking_method.unique()[0]
            cRoG['repetition'] = i
            #print(type(cRoG)) #<class 'pandas.core.frame.DataFrame'>
            t_cloaked_95mcp_l_cRoG.append(cRoG)
                
            # change in trajectory length - movingpandas
            c_traj_lngth_km = cmetrcs.get_change_in_traj_l_km_clked(t_cloaked_95mcp_r, tid_l_df)     
            # add info on sig level
            c_traj_lngth_km['cloaking_method'] = t_cloaked_95mcp[i_sig].cloaking_method.unique()[0]
            c_traj_lngth_km['repetition'] = i
            t_cloaked_95mcp_l_ctrajlngth.append(c_traj_lngth_km) 

            # only keep last cloaking version (or first, or a random?)
            if i == max(clking_repetition):
                #print(f'appending {i}th cloaked version to list')
                t_cloaked_95mcp_l.append(t_cloaked_95mcp[i_sig])

    t_cloaked_95mcp_df = pd.concat(t_cloaked_95mcp_l)
    t_cloaked_95mcp_df_il = pd.concat(t_cloaked_95mcp_l_il)
    t_cloaked_95mcp_df_cRoG = pd.concat(t_cloaked_95mcp_l_cRoG)
    t_cloaked_95mcp_df_ctrajlngth = pd.concat(t_cloaked_95mcp_l_ctrajlngth)
    
    return(t_cloaked_95mcp_df, t_cloaked_95mcp_df_il, t_cloaked_95mcp_df_cRoG, t_cloaked_95mcp_df_ctrajlngth)

#%% GET TRAJ LENGTH CHANGE ONLY
#### 

def get_cloaking_metrics_length(traj_u, c_dist_stp_r10_u, mcp95_gdf, clking_range, rg_df, tid_l_df, clking_repetition = range(100), siglevel_l = [2, 4, 5, 10]):
    t_cloaked_95mcp_l = []
    t_cloaked_95mcp_l_il = []
    t_cloaked_95mcp_l_cRoG = []
    t_cloaked_95mcp_l_ctrajlngth = []
    
    for i in clking_repetition:
        print(f'cloaking round {i}')
        t_cloaked_95mcp = clk.get_cloaked_siglevels_t(traj_u, mcp95_gdf, c_dist_stp_r10_u, clking_range, siglevel = siglevel_l)
        for i_sig in range(len(siglevel_l)):
            t_cloaked_95mcp[i_sig]['repetition'] = i
            
        # calculating information loss for each repetition
        print('calculating metrics')
        for i_sig in range(len(siglevel_l)):
            # for rog - skmob trajectory format:
            t_cloaked_95mcp_r = t_cloaked_95mcp[i_sig][['uid', 'tid','lat', 'lng', 'datetime_gmt']].copy()
                
            # change in trajectory length - movingpandas
            c_traj_lngth_km = cmetrcs.get_change_in_traj_l_km_clked(t_cloaked_95mcp_r, tid_l_df)     
            # add info on sig level
            c_traj_lngth_km['cloaking_method'] = t_cloaked_95mcp[i_sig].cloaking_method.unique()[0]
            c_traj_lngth_km['repetition'] = i
            t_cloaked_95mcp_l_ctrajlngth.append(c_traj_lngth_km) 

            # only keep last cloaking version (or first, or a random?)
            if i == max(clking_repetition):
                print(f'appending {i}th cloaked version to list')
                t_cloaked_95mcp_l.append(t_cloaked_95mcp[i_sig])

    t_cloaked_95mcp_df = pd.concat(t_cloaked_95mcp_l)
    t_cloaked_95mcp_df_ctrajlngth = pd.concat(t_cloaked_95mcp_l_ctrajlngth)
    
    return(t_cloaked_95mcp_df, t_cloaked_95mcp_df_ctrajlngth)

#### HERE
#%% sample on 3 users, repeating twice, for two significance levels - 4 mins
%%time
reload(cmetrcs)

grouped = traj_gdf_nf_a_2193_u_random_s.groupby('uid')
# could deledte traj_gdf_nf_a_2193 to save memory

cloaked_t = []
cloaked_t_lchng = []

for u, gdf in grouped:
    # splitting into groups by user twice, because one of the cloaking functions also filters by user
    print('uid:', u)
    # print how many users have been cloaked
    # less print outputs?
    t_cloaked_95mcp_l_r200300, t_cloaked_95mcp_l_lengthchng_r200300 = get_cloaking_metrics_length(gdf, c_dist_stp_r10, mcp95_gdf, range(200,301), rg_df= rg_df, tid_l_df= tid_l_df, clking_repetition = range(2), siglevel_l = [2, 5])
    
    cloaked_t.append(t_cloaked_95mcp_l_r200300)
    cloaked_t_lchng.append(t_cloaked_95mcp_l_lengthchng_r200300)


#%%
print(type(cloaked_t_lchng))
print(len(cloaked_t_lchng))

#%% one df per user
print(cloaked_t_lchng[0].repetition.unique())
print(cloaked_t_lchng[0].cloaking_method.unique())
cloaked_t_lchng[0][['date', 'uid']] = cloaked_t_lchng[0]['tid'].str.split('_', expand=True)
print(cloaked_t_lchng[0].uid.unique())
cloaked_t_lchng[0].head()

#%% apply function to multiple users
# create sample of multiple users
# pick random user
u_random_s = np.random.choice(traj_gdf_nf_a_2193['uid'], size=3, replace=False)
print(u_random_s)

# subset nf trajectories for user
traj_gdf_nf_a_2193_u_random_s = traj_gdf_nf_a_2193[traj_gdf_nf_a_2193['uid'].isin(u_random_s)]
# subset ranked clusters for user
c_dist_stp_r10_u_random_s = c_dist_stp_r10[c_dist_stp_r10['uid'].isin(u_random_s)]

del c_dist_stp_r10
del traj_gdf_nf_a_2193
del u_random_s

#%%
reload(clk)
reload(cmetrcs)
#%% apply cloaking function to users, user by users 
%%time
# grouped = traj_gdf_nf_a_2193_u_random_s.groupby('uid')
grouped = traj_gdf_nf_a_2193.groupby('uid')
# could deledte traj_gdf_nf_a_2193 to save memory

cloaked_t = []
cloaked_t_il = []
cloaked_t_rog = []
cloaked_t_trajLength = []

for u, gdf in grouped:
    # splitting into groups by user twice, because one of the cloaking functions also filters by user
    print('uid:', u)
    # print how many users have been cloaked
    # less print outputs?
    t_cloaked_95mcp_l_r200300, t_cloaked_95mcp_l_il_r200300, t_cloaked_95mcp_l_cRoG_r200300, t_cloaked_95mcp_l_chngeTrajLngth_r200300 = get_cloaking_metrics(gdf, c_dist_stp_r10, mcp95_gdf, range(200,301), rg_df= rg_df, tid_l_df= tid_l_df, clking_repetition = range(50), siglevel_l = [2, 4, 5, 10])
    
    cloaked_t.append(t_cloaked_95mcp_l_r200300)
    cloaked_t_il.append(t_cloaked_95mcp_l_il_r200300)
    cloaked_t_rog.append(t_cloaked_95mcp_l_cRoG_r200300)
    cloaked_t_trajLength.append(t_cloaked_95mcp_l_chngeTrajLngth_r200300)
#%%  HERE HERE
# started previous cell at 7:20pm on 14 Sep 24, still running 16 Sep 10:30pm
# 24.81 GB of RAM
# repeating cloaking 50 times
# 3 metrics
# sig levels 2, 4, 5 and 10
# done before 17 Sep 9:30am, now 28GB RAM --> well over 48 hours, for 86 users

# printing 'cloaked at range() etc' even though print statement is commented out

print(len(cloaked_t)) # expected one for each user
print(len(cloaked_t_il))  
print(len(cloaked_t_rog)) 
print(len(cloaked_t_trajLength))
#%% look at tid and user - traj length
cloaked_t_trajLength[0][['date', 'uid']] = cloaked_t_trajLength[0]['tid'].str.split('_', expand=True)
print(cloaked_t_trajLength[0].repetition.unique())
print(cloaked_t_trajLength[0].cloaking_method.unique())
cloaked_t_trajLength[0].head()

#%% add uid to trajLength
for i in range(len(cloaked_t_trajLength)):
    print(i)
    cloaked_t_trajLength[i][['date', 'uid']] = cloaked_t_trajLength[i]['tid'].str.split('_', expand=True)

#%%
print(type(cloaked_t)) # list
print(type(cloaked_t_il))  
print(type(cloaked_t_rog)) 
#%%
%%time
from typing import Literal

def df_l_to_parquet(l_df: list, file_name: str, trajOrPoi: Literal['cloaked_traj', 'points_cloaked'], crange: Literal['range200300'], cmcp: Literal['95mcp'], output_path = 'E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/'):
    for i in range(0, len(l_df)):
        uid = l_df[i].uid.unique()[0]
        l_df[i].to_parquet(f'{output_path}{trajOrPoi}/after100r/metrics/{file_name}_{crange}_{cmcp}_{uid}.parquet', engine='fastparquet')
        print(f'saved to to_parquet {trajOrPoi}/{file_name}_{crange}_{cmcp}_{uid}.to_parquet')


df_l_to_parquet(cloaked_t_il, 'r50_cloaked_t_il', 'cloaked_traj', 'range200300', '95mcp' )
df_l_to_parquet(cloaked_t_rog, 'r50_cloaked_t_rog', 'cloaked_traj', 'range200300', '95mcp' )
df_l_to_parquet(cloaked_t_trajLength, 'r50_cloaked_t_trajLength', 'cloaked_traj', 'range200300', '95mcp' )


#%% 17 min
%%time 
def df_l_to_csv(l_df: list, file_name: str, trajOrPoi: Literal['cloaked_traj', 'points_cloaked'], crange: Literal['range200300'], cmcp: Literal['95mcp'], output_path = 'E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/'):
    for i in range(0, len(l_df)):
        uid = l_df[i].uid.unique()[0]
        l_df[i].to_csv(f'{output_path}{trajOrPoi}/after100r/metrics/{file_name}_{crange}_{cmcp}_{uid}.csv', index=False)
        print(f'saved to csv {trajOrPoi}//after100r/metrics/{file_name}_{crange}_{cmcp}_{uid}.csv')

df_l_to_csv(cloaked_t, 'r50_cloaked_t', 'cloaked_traj', 'range200300', '95mcp')



#%% only for one user - different user for cloaked traj and metrics
print('information loss:')
for i in range(len(cloaked_t_il)):
    print(cloaked_t_il[i].uid.unique()) # one df per user, all cloaking methods and repetitions within this one df
    print(cloaked_t_il[i].repetition.unique())
    print(cloaked_t_il[i].cloaking_method.unique())
#%%
print('')
print('radius of gyration')
for i in range(len(cloaked_t_rog)):
    print(cloaked_t_rog[i].uid.unique()) # one df per user, all cloaking methods and repetitions within this one df
    print(cloaked_t_rog[i].repetition.unique())
    print(cloaked_t_rog[i].cloaking_method.unique())
#%% cloaked_t_trajLength
print('')
print('cloaked_t_trajLength, r50')
for i in range(len(cloaked_t_trajLength)):
    print(cloaked_t_trajLength[i].uid.unique()) # one df per user, all cloaking methods and repetitions within this one df
    print(cloaked_t_trajLength[i].repetition.unique())
    print(cloaked_t_trajLength[i].cloaking_method.unique())

#%%
for i in range(len(cloaked_t)):
    print(cloaked_t[i].uid.unique()) # one df per user, all cloaking methods and repetitions within this one df
    print(cloaked_t[i].repetition.unique()) # should only be the last repetition
    print(cloaked_t[i].cloaking_method.unique())

    print('')
    # 







# %%

#%%


################

#%% look at output
# RAM after running for loop for one user, cloaking 10 times at all sig levels for that range: 6GB, before 5.7
# cloaking 10 times for one user: 1 min 23
print(len(t_cloaked_95mcp_r200300_l_il)) # 40: cloaked at sig level 2, 4, 5, 10 - repeat 10 times
print(len(t_cloaked_95mcp_r200300_l_cRoG)) # 40
print(len(t_cloaked_95mcp_r200300_l)) # 1 cloaked trajectory

#%% look at difference in information loss
t_cloaked_95mcp_r200300_il_repeated100 = pd.concat(cloaked_t_il)
print(t_cloaked_95mcp_r200300_RoG_repeated100)
t_cloaked_95mcp_r200300_il_repeated100.sort_values(by=['uid','cloaking_method', 'repetition'], ascending=True)
#%% groupby cloaking method, look at standard deviation of change
# get number of repetitions for column names
r = t_cloaked_95mcp_r200300_il_repeated100.repetition.max() + 1
t_cloaked_95mcp_r200300_il_repeated100.groupby(['uid', 'cloaking_method']).agg({'percentage_pts_lst': ['min', 'max', 'median', 'std']}).reset_index().rename(columns={'percentage_pts_lst': f'median_infoloss_rep{r}'})

#%%
il_std = t_cloaked_95mcp_r200300_il_repeated100.groupby(['uid', 'cloaking_method'])['percentage_pts_lst'].std().reset_index().rename(columns={'percentage_pts_lst': 'std'})
print(f'standard deviation in information loss by user and cloaking method (repeated {t_cloaked_95mcp_r200300_il_repeated100.repetition.nunique()} times)')
il_std
#%% 
print(f'MEDIAN standard deviation in information loss by user and cloaking method \n(repeated {t_cloaked_95mcp_r200300_il_repeated100.repetition.nunique()} times), 95% MCP')
il_std.groupby('cloaking_method').agg({'std': ['min', 'max', 'median', 'std']}).reset_index().rename(columns={'std': f'std_infoloss_rep{r}'})



#%% look at difference in radius of gyration
t_cloaked_95mcp_r200300_RoG_repeated100 = pd.concat(cloaked_t_rog)
print(t_cloaked_95mcp_r200300_RoG_repeated100)
t_cloaked_95mcp_r200300_RoG_repeated100.sort_values(by=['uid','cloaking_method', 'repetition'], ascending=True)
#%%groupby cloaking method, look at standard deviation of change
t_cloaked_95mcp_r200300_RoG_repeated100.groupby(['uid','cloaking_method']).agg({'per_change_RoG': ['min', 'max', 'median', 'std']}).reset_index().rename(columns={'per_change_RoG': f'median_per_change_RoG_rep{r}'})
#%%
RoG_std = t_cloaked_95mcp_r200300_RoG_repeated100.groupby(['uid', 'cloaking_method'])['per_change_RoG'].std().reset_index().rename(columns={'per_change_RoG': 'std'})
print(f'standard deviation in Radius of Gyration by user and cloaking method (repeated {t_cloaked_95mcp_r200300_RoG_repeated100.repetition.nunique()} times)')
RoG_std
#%% 
print(f'MEDIAN standard deviation in Radius of Gyration by user and cloaking method \n(repeated {t_cloaked_95mcp_r200300_RoG_repeated100.repetition.nunique()} times), 95% MCP')
RoG_std.groupby('cloaking_method').agg({'std': ['min', 'max', 'median', 'std']}).reset_index().rename(columns={'std': f'std_infoloss_rep{r}'})


#%% differences in trajectory length change
# cloaked_t_trajLength
t_cloaked_95mcp_r200300_trajlength_repeated50 = pd.concat(cloaked_t_trajLength)
print(t_cloaked_95mcp_r200300_trajlength_repeated50)
t_cloaked_95mcp_r200300_trajlength_repeated50.sort_values(by=['uid','cloaking_method', 'repetition'], ascending=True)
#%%groupby cloaking method, look at standard deviation of change
t_cloaked_95mcp_r200300_trajlength_repeated50.groupby(['uid','cloaking_method']).agg({'per_change_tid': ['min', 'max', 'median', 'std']}).reset_index().rename(columns={'per_change_tid': f'median_per_change_trajLenggth_km_tid_rep{r}'})
#%%
trajLength_std = t_cloaked_95mcp_r200300_trajlength_repeated50.groupby(['uid', 'cloaking_method'])['per_change_tid'].std().reset_index().rename(columns={'per_change_tid': 'std'})
print(f'standard deviation in trajectory length by tid of user and cloaking method (repeated {t_cloaked_95mcp_r200300_trajlength_repeated50.repetition.nunique()} times)')
trajLength_std
#%% 
print(f'MEDIAN standard deviation in trajectory length by tid and user and cloaking method \n(repeated {t_cloaked_95mcp_r200300_trajlength_repeated50.repetition.nunique()} times), 95% MCP')
trajLength_std.groupby('cloaking_method').agg({'std': ['min', 'max', 'median', 'std']}).reset_index().rename(columns={'std': f'std_trajlength_rep{r}'})




##################################################
############## median Information Loss ###########
##################################################


#%% split into separate columns based on _
cloaking_info = t_cloaked_95mcp_r200300_il_repeated100['cloaking_method'].str.split('_', expand=True)
cloaking_info.columns = ['sigLoc', 'og_cloakingRange']
t_cloaked_95mcp_r200300_il_repeated100 = pd.concat([t_cloaked_95mcp_r200300_il_repeated100, cloaking_info], axis=1)
t_cloaked_95mcp_r200300_il_repeated100['sigLoc_int'] = t_cloaked_95mcp_r200300_il_repeated100['sigLoc'].str.split('sigLoc').str[0].astype(int)
t_cloaked_95mcp_r200300_il_repeated100.head()

#%% boxplot for information loss
import seaborn as sns
import matplotlib.pyplot as plt
plt.style.use('ggplot')
sns.set(style='whitegrid')
plt.figure(figsize=(8, 6)) 

sns.boxplot(x='og_cloakingRange', y='percentage_pts_lst', hue= 'sigLoc_int',data=t_cloaked_95mcp_r200300_il_repeated100)

#plt.gca().invert_yaxis()
#plt.title('Information loss after repeating cloaking 100 times')
plt.xlabel('Cloaking radius (m)')
plt.ylabel('information loss (%) by user')
plt.legend(title = 'level of significance cloaked', bbox_to_anchor=(1.05, 1.0), loc='upper left')

plt.savefig('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after100r/metrics/il_by_uid_t_cloaked_95mcp_r200300_repeated100.png', dpi=300, transparent=True)

plt.show()







#%%
##################################################
############## Radius of Gyration ################
##################################################
#%%
#%% split into separate columns based on _
cloaking_info_rog = t_cloaked_95mcp_r200300_RoG_repeated100['cloaking_method'].str.split('_', expand=True)
cloaking_info_rog.columns = ['sigLoc', 'og_cloakingRange']
t_cloaked_95mcp_r200300_RoG_repeated100 = pd.concat([t_cloaked_95mcp_r200300_RoG_repeated100, cloaking_info], axis=1)
t_cloaked_95mcp_r200300_RoG_repeated100['sigLoc_int'] = t_cloaked_95mcp_r200300_RoG_repeated100['sigLoc'].str.split('sigLoc').str[0].astype(int)
t_cloaked_95mcp_r200300_RoG_repeated100.head()

#%% visualise change in radius of gyration
sns.boxplot(x='og_cloakingRange', y='per_change_RoG', hue= 'sigLoc_int', data=t_cloaked_95mcp_r200300_RoG_repeated100)

#plt.gca().invert_yaxis()
#plt.title('Information loss after repeating cloaking 100 times')
plt.xlabel('Cloaking radius (m)')
plt.ylabel('change in Radius of Gyration (%) by user')
plt.legend(title = 'level of significance cloaked', bbox_to_anchor=(1.05, 1.0), loc='upper left')

plt.savefig('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after100r/metrics/change_RoG_by_uid_t_cloaked_95mcp_r200300_r100.png', dpi=300, transparent=True)

plt.show()





#%%
##################################################
##### change in trajctory length - by TID? #######
##################################################
# t_cloaked_95mcp_r200300_trajlength_repeated50
#%% split into separate columns based on _
t_cloaked_95mcp_r200300_trajlength_repeated50[['sigLoc', 'og_cloakingRange']] = t_cloaked_95mcp_r200300_trajlength_repeated50['cloaking_method'].str.split('_', expand=True)
t_cloaked_95mcp_r200300_trajlength_repeated50['sigLoc_int'] = t_cloaked_95mcp_r200300_trajlength_repeated50['sigLoc'].str.split('sigLoc').str[0].astype(int)
t_cloaked_95mcp_r200300_trajlength_repeated50.head()

#%% # ValueError: cannot reindex on an axis with duplicate labels
# --> duplicate column names in your DataFrame
has_duplicate_index = t_cloaked_95mcp_r200300_trajlength_repeated50.index.duplicated().any()
has_duplicate_columns = t_cloaked_95mcp_r200300_trajlength_repeated50.columns.duplicated().any()
print(f"Index has duplicates: {has_duplicate_index}")
print(f"Columns have duplicates: {has_duplicate_columns}")
#%%
t_cloaked_95mcp_r200300_trajlength_repeated50_ri = t_cloaked_95mcp_r200300_trajlength_repeated50.reset_index()

print(len(t_cloaked_95mcp_r200300_trajlength_repeated50_ri))
print(t_cloaked_95mcp_r200300_trajlength_repeated50_ri['index'].nunique())
#%%
t_cloaked_95mcp_r200300_trajlength_repeated50.reset_index(inplace=True)

has_duplicate_index = t_cloaked_95mcp_r200300_trajlength_repeated50.index.duplicated().any()
print(f"Index has duplicates: {has_duplicate_index}")


#%% visualise change in trajectory length
sns.boxplot(x='og_cloakingRange', y='per_change_tid', hue= 'sigLoc_int', data=t_cloaked_95mcp_r200300_trajlength_repeated50)

plt.title('x=og_cloakingRange, y=per_change_tid, hue= sigLoc_int, data=t_cloaked_95mcp_r200300_trajlength_repeated50 \n')

plt.xlabel('Cloaking radius (m)')
plt.ylabel('change in trajectory length (%) by tid')
plt.legend(title = 'level of significance cloaked', bbox_to_anchor=(1.05, 1.0), loc='upper left')

#plt.ylim(0,25)
plt.savefig('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after100r/metrics/change_trajLength_by_tuid_t_cloaked_95mcp_r200300_r50.png', dpi=300, transparent=True)

plt.show()

#%% 
#t_cloaked_95mcp_r200300_trajlength_repeated50.groupby(['og_cloakingRange', 'sigLoc'])['per_change_tid'].median()
t_cloaked_95mcp_r200300_trajlength_repeated50.groupby(['og_cloakingRange', 'sigLoc']).agg({'per_change_tid': ['min', 'max', 'median', 'std']})

#%%
print(len(t_cloaked_95mcp_r200300_trajlength_repeated50))
print(t_cloaked_95mcp_r200300_trajlength_repeated50.uid.nunique())
print(t_cloaked_95mcp_r200300_trajlength_repeated50.tid.nunique())
print(t_cloaked_95mcp_r200300_trajlength_repeated50.cloaking_method.unique())
print(t_cloaked_95mcp_r200300_trajlength_repeated50.repetition.unique())

#%%
t_cloaked_95mcp_r200300_trajlength_repeated50.sort_values(by='per_change_tid', ascending=False).head()
#%%
t_cloaked_95mcp_r200300_trajlength_repeated50[t_cloaked_95mcp_r200300_trajlength_repeated50['per_change_tid']>= 8]


#%%
print(t_cloaked_95mcp_r200300_trajlength_repeated50.per_change_tid.nunique())
print(t_cloaked_95mcp_r200300_trajlength_repeated50.per_change_tid.min())
print(t_cloaked_95mcp_r200300_trajlength_repeated50.per_change_tid.max())
print(t_cloaked_95mcp_r200300_trajlength_repeated50.per_change_tid.median())

#%% median change (% decreased) in trajectory length by user
t = t_cloaked_95mcp_r200300_trajlength_repeated50.groupby(['og_cloakingRange', 'sigLoc', 'uid'])['per_change_tid'].median().reset_index()
print(t.sigLoc.unique())

#%% understand the median
print(len(t_cloaked_95mcp_r200300_trajlength_repeated50))
print(t_cloaked_95mcp_r200300_trajlength_repeated50.tid.nunique())
print(len(t_cloaked_95mcp_r200300_trajlength_repeated50)/t_cloaked_95mcp_r200300_trajlength_repeated50.tid.nunique())

t_cloaked_95mcp_r200300_trajlength_repeated50.groupby(['cloaking_method', 'repetition'])['tid'].nunique().reset_index() # different number of unqiue tid's per cloaking method
#%% understand the median
t_cloaked_95mcp_r200300_trajlength_repeated50.head()
# one row per tid and cloaking method and repetition
# on  boxplot: y by x
# y: metric values - per user or tid depending on metric. values of all 50 or 100 repetitions.
# x: cloaking method (range, subgrouped by number of significant locations cloaked)


#%% look at change in trajectory length by user
# option one: look at median change in trajectory length by user

#%% option two: look at median trajectory length before and after cloaking, then calculate change, by repetition
# (2a) one point per repeat cloaking
u_median_trajlength_r50 = t_cloaked_95mcp_r200300_trajlength_repeated50.groupby(['cloaking_method', 'uid', 'repetition'])[['traj_length_km', 'nf_traj_length_km']].median().reset_index().rename(columns = {'traj_length_km':'after_median_traj_length_km', 'nf_traj_length_km':'before_median_traj_length_km'})
u_median_trajlength_r50['change_median_trajlength'] = u_median_trajlength_r50['before_median_traj_length_km'] - u_median_trajlength_r50['after_median_traj_length_km']
u_median_trajlength_r50['per_change_median_trajlength'] = (u_median_trajlength_r50['change_median_trajlength'] / u_median_trajlength_r50['before_median_traj_length_km']) * 100

u_median_trajlength_r50.head()

#%% visualise change in trajectory length - opion 2a
u_median_trajlength_r50[['sigLoc', 'og_cloakingRange']] = u_median_trajlength_r50['cloaking_method'].str.split('_', expand=True)
u_median_trajlength_r50['sigLoc_int'] = u_median_trajlength_r50['sigLoc'].str.split('sigLoc').str[0].astype(int)

sns.boxplot(x='og_cloakingRange', y='per_change_median_trajlength', hue= 'sigLoc_int', data=u_median_trajlength_r50)

plt.title('option 2a: look at median trajectory length before and after cloaking, then calculate change, by repetition \n one point per repeat cloaking\n x=og_cloakingRange, y=per_change_median_trajlength, hue= sigLoc_int, data=u_median_trajlength_r50 \n')

plt.xlabel('Cloaking radius (m)')
plt.ylabel('median change in trajectory length (%) by user')
plt.legend(title = 'level of significance cloaked', bbox_to_anchor=(1.05, 1.0), loc='upper left')

#plt.ylim(0,25)
#plt.savefig('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after100r/metrics/change_trajLength_by_tuid_t_cloaked_95mcp_r200300_r50.png', dpi=300, transparent=True)

plt.show()


#%% option two: look at median trajectory length before and after cloaking, then calculate change, by repetition
# (2b) median of all cloaking repetitions 
u_median_trajlength = t_cloaked_95mcp_r200300_trajlength_repeated50.groupby(['cloaking_method', 'uid'])[['traj_length_km', 'nf_traj_length_km']].median().reset_index().rename(columns = {'traj_length_km':'after_median_traj_length_km', 'nf_traj_length_km':'before_median_traj_length_km'})
u_median_trajlength['change_median_trajlength'] = u_median_trajlength['before_median_traj_length_km'] - u_median_trajlength['after_median_traj_length_km']
u_median_trajlength['per_change_median_trajlength'] = (u_median_trajlength['change_median_trajlength'] / u_median_trajlength['before_median_traj_length_km']) * 100

u_median_trajlength.head()

#%% visualise change in trajectory length - opion 2a
u_median_trajlength[['sigLoc', 'og_cloakingRange']] = u_median_trajlength['cloaking_method'].str.split('_', expand=True)
u_median_trajlength['sigLoc_int'] = u_median_trajlength['sigLoc'].str.split('sigLoc').str[0].astype(int)

sns.boxplot(x='og_cloakingRange', y='per_change_median_trajlength', hue= 'sigLoc_int', data=u_median_trajlength)

plt.title('option 2b: look at median trajectory length before and after cloaking, then calculate change, by repetition \n median of all cloaking repetitions \n x=og_cloakingRange, y=per_change_median_trajlength, hue= sigLoc_int, data=u_median_trajlength \n')

plt.xlabel('Cloaking radius (m)')
plt.ylabel('median change in trajectory length (%) by user')
plt.legend(title = 'level of significance cloaked', bbox_to_anchor=(1.05, 1.0), loc='upper left')

#plt.ylim(0,25)
#plt.savefig('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after100r/metrics/change_trajLength_by_tuid_t_cloaked_95mcp_r200300_r50.png', dpi=300, transparent=True)

plt.show()


#%% 
###########################
###########################
###########################
# cloaking at 100 to 150m
# repeat cloaking 10 times
# only five, not also 4 significant locations - outcome similair at 200 to 300 m range
#%%
%%time
# started at 5:45pm on 17 Sep - 10h 29 min
# 10 repeats, only cloaking sig loc 2,5, and 10
# grouped = traj_gdf_nf_a_2193_u_random_s.groupby('uid')
grouped = traj_gdf_nf_a_2193.groupby('uid')
# could deledte traj_gdf_nf_a_2193 to save memory

cloaked_t = []
cloaked_t_il = []
cloaked_t_rog = []
cloaked_t_trajLength = []
u_n = 0
n_u = len(grouped)

for u, gdf in grouped:
    # splitting into groups by user twice, because one of the cloaking functions also filters by user
    print(f'cloaking {u_n} out of {n_u} users')

    t_cloaked_95mcp_l_r200300, t_cloaked_95mcp_l_il_r200300, t_cloaked_95mcp_l_cRoG_r200300, t_cloaked_95mcp_l_chngeTrajLngth_r200300 = get_cloaking_metrics(gdf, c_dist_stp_r10, mcp95_gdf, range(100,151), rg_df= rg_df, tid_l_df= tid_l_df, clking_repetition = range(10), siglevel_l = [2, 5, 10])
    
    cloaked_t.append(t_cloaked_95mcp_l_r200300)
    cloaked_t_il.append(t_cloaked_95mcp_l_il_r200300)
    cloaked_t_rog.append(t_cloaked_95mcp_l_cRoG_r200300)
    cloaked_t_trajLength.append(t_cloaked_95mcp_l_chngeTrajLngth_r200300)
    u_n = u_n +1


#%% have overwritten lists for range 200 - 300 with outcomes from 100 to 150
print(len(cloaked_t)) # one df for each user
print(type(cloaked_t[0]))
cloaked_t[0].head()
#%% export cloaked trajectories -12 min
%%time
df_l_to_csv(cloaked_t, 'r10_cloaked_t', 'cloaked_traj', 'range100150', '95mcp')

#%%
print(len(cloaked_t)) # expected one for each user
print(len(cloaked_t_il))  
print(len(cloaked_t_rog)) 
print(len(cloaked_t_trajLength))
#%% look at tid and user - traj length
cloaked_t_trajLength[0][['date', 'uid']] = cloaked_t_trajLength[0]['tid'].str.split('_', expand=True)
print(cloaked_t_trajLength[0].repetition.unique())
print(cloaked_t_trajLength[0].cloaking_method.unique())
cloaked_t_trajLength[0].head()

#%% add uid to trajLength
for i in range(len(cloaked_t_trajLength)):
    print(i)
    cloaked_t_trajLength[i][['date', 'uid']] = cloaked_t_trajLength[i]['tid'].str.split('_', expand=True)

#%%
print(type(cloaked_t)) # list
print(type(cloaked_t_il))  
print(type(cloaked_t_rog)) 
#%% export metrics of range 100 to 150 to parquet
%%time
from typing import Literal

def df_l_to_parquet(l_df: list, file_name: str, trajOrPoi: Literal['cloaked_traj', 'points_cloaked'], crange: Literal['range200300'], cmcp: Literal['95mcp'], output_path = 'E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/'):
    for i in range(0, len(l_df)):
        uid = l_df[i].uid.unique()[0]
        l_df[i].to_parquet(f'{output_path}{trajOrPoi}/after100r/metrics/{file_name}_{crange}_{cmcp}_{uid}.parquet', engine='fastparquet')
        print(f'saved to to_parquet {trajOrPoi}/{file_name}_{crange}_{cmcp}_{uid}.to_parquet')


df_l_to_parquet(cloaked_t_il, 'r10_cloaked_t_il', 'cloaked_traj', 'range100150', '95mcp' )
df_l_to_parquet(cloaked_t_rog, 'r10_cloaked_t_rog', 'cloaked_traj', 'range100150', '95mcp' )
df_l_to_parquet(cloaked_t_trajLength, 'r10_cloaked_t_trajLength', 'cloaked_traj', 'range100150', '95mcp' )

################
#%% combine information of different cloaking methods
#########

#%% information loss
cloaked_t_il # r10, range 100 to 150

# boxplot


#%%
######################################
##### CLOAKING RANGE 400 to 500 ######
######################################


#%% load data
#traj_gdf_nf_a_2193
#c_dist_stp_r10
#mcp95_gdf
#rg_df
tid_l_df = pd.read_csv('output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after100r/metrics/traj_gdf_nf_a_2193_tid_l_km.csv')

#%% write final function for cloaking
def get_cloaked_traj_m(traj_gdf, clusters_ranked, mcp_gdf, cloakingrange, rog_nf_df, traj_lngth_nf_df, clking_rptn_rng, siglvl_clkd_l):

    grouped = traj_gdf.groupby('uid')

    cloaked_t = []
    cloaked_t_il = []
    cloaked_t_rog = []
    cloaked_t_trajLength = []

    for u, gdf in grouped:
        # splitting into groups by user twice, because one of the cloaking functions also filters by user
        print('uid:', u)
        # print how many users have been cloaked
        # less print outputs?
        t_cloaked, t_cloaked_il, t_cloaked_cRoG, t_cloaked_chngeTrajLngth = get_cloaking_metrics(gdf, clusters_ranked, mcp_gdf, cloakingrange, rg_df= rog_nf_df, tid_l_df= traj_lngth_nf_df, clking_repetition = clking_rptn_rng, siglevel_l = siglvl_clkd_l)
    
        cloaked_t.append(t_cloaked)
        cloaked_t_il.append(t_cloaked_il)
        cloaked_t_rog.append(t_cloaked_cRoG)
        cloaked_t_trajLength.append(t_cloaked_chngeTrajLngth)

    return(cloaked_t, cloaked_t_il, cloaked_t_rog, cloaked_t_trajLength)

#%% cloaking at range 400 to 500
%%time
# 15GB before
# started around 11:22am on 19 Sep - wall time 8h 11min, cpu times 7h 59min
# cleared interactive window before running
cloaked_t_mcp95_r400500_s2510, cloaked_t_il_mcp95_r400500_s2510, cloaked_t_rog_mcp95_r400500_s2510, cloaked_t_trajLength_mcp95_r400500_s2510 = get_cloaked_traj_m(traj_gdf_nf_a_2193, c_dist_stp_r10, mcp95_gdf, range(400,501), rg_df, tid_l_df, range(10), [2, 5, 10])

#%% save cloaking and metrics
%%time
from typing import Literal
from datetime import datetime


def df_l_to_parquet(l_df: list, file_name: str, trajOrPoi: Literal['cloaked_traj', 'points_cloaked'], crange: Literal['range100150','range200300', 'range400500'], cmcp: Literal['95mcp'], output_path = 'E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/'):
    
    # get datetime
    dt = datetime.now().strftime('%Y-%m-%d %H:%M:%S').replace(' ', '-').replace(':', '-')
    folder_metric = file_name + '_' + dt

    subpath = f'{output_path}/{trajOrPoi}/after10r/{crange}/metrics/'

    # create new folder
    try:
        
        path_folder_metric = os.path.join(subpath, folder_metric)
        os.makedirs(path_folder_metric)

        print(f'Folder {folder_metric} created successfully')
    except FileExistsError:
        print(f'Folder {folder_metric} already exists')

    
    for i in range(0, len(l_df)):
        if 'trajLength' in file_name:
            #get uid
            l_df[i][['date', 'uid']] = l_df[i]['tid'].str.split('_', expand=True)
        uid = l_df[i].uid.unique()[0]

        if 'il' in file_name or 'rog' in file_name or 'trajLength' in file_name:
            l_df[i].to_parquet(f'{subpath}/{folder_metric}/{file_name}_{crange}_{cmcp}_{uid}.parquet', engine='fastparquet')
            print(f'saved to to_parquet {file_name}_{crange}_{cmcp}_{uid}.to_parquet')
        else:
            l_df[i].to_csv(f'{subpath}/{folder_metric}/{file_name}_{crange}_{cmcp}_{uid}.csv', index=False)
            print(f'saved to csv {trajOrPoi}/after100r/metrics/{file_name}_{crange}_{cmcp}_{uid}.csv')



df_l_to_parquet(cloaked_t_il_mcp95_r400500_s2510, 'r10_cloaked_t_il', 'cloaked_traj', 'range400500', '95mcp' )
df_l_to_parquet(cloaked_t_rog_mcp95_r400500_s2510, 'r10_cloaked_t_rog', 'cloaked_traj', 'range400500', '95mcp' )
df_l_to_parquet(cloaked_t_trajLength_mcp95_r400500_s2510, 'r10_cloaked_t_trajLength', 'cloaked_traj', 'range400500', '95mcp' )

#%% save cloaked trajecory
%%time
df_l_to_parquet(cloaked_t_mcp95_r400500_s2510, 'r10_cloaked_t', 'cloaked_traj', 'range400500', '95mcp')
