#%% import packages and set working directory
import os
import numpy as np
import pandas as pd 
import geopandas as gpd
import shapely
import shapely.geometry

from datetime import date

import skmob
from skmob.measures.individual import radius_of_gyration


# set wd
#os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.chdir('/Users/maikegatzlaff/Library/CloudStorage/OneDrive-TheUniversityofAuckland/DataProcessing/MovementAnonymisation/Cloaking_top100_alltime/')



#%%# load data
# cloaked trajectories
cloaked = pd.read_csv('Output_Cloaking_top100_alltime/anonymised/cloaked/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked.csv')  
cloaking_uo60s_df = pd.read_csv('Output_Cloaking_top100_alltime/anonymised/cloaked/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_si_uo60s.csv')  
cloaking_uo10s_df = pd.read_csv('Output_Cloaking_top100_alltime/anonymised/cloaked/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_si_uo10s.csv')  
# raw ranked trajectories with some characteristics
# ('dataSample', 'method', 'u_radius_of_gyration_km','u_tpts', 'u_CenterOfMass', 'u_stationarity', 'u_regularity','u_median_traj_sampling_s', 'u_median_traj_length_km','traj_sampling_s', 'traj_length_km', 't_l_m')
t_2193_sig_desc = pd.read_csv('Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_significantLocations_incrawcharacteristics.csv')  
t_2193_sig_desc.method.unique()

#%% DURATION and LocNum
# Duration: "indicates the time spent at the same location by an individual"
# given: stop duration at each stop...
# needed: reoccurance of stops by individuals to get total time spent at location
# --> links to LocNum: "indicates the number of distinct locations visited by an individual." 

# stops detected with humobi

# humobi metrics
# number of distinct locations
# distinct_total = num_of_distinct_locations(df_sel_dbscan_time)
# visitation frequency
# vfreq = visitation_frequency(df_sel_dbscan_time)

t_2193_sig_desc.head() # raw df

#%%

#%% JS divergence
# https://stats.stackexchange.com/questions/483871/what-is-the-correct-way-to-implement-jensen-shannon-distance
# 23 jul 2021 by Shiva Parsa Rad
import scipy
from scipy.stats import entropy
from numpy.linalg import norm
import numpy as np

def JSD(P, Q):
    _P = P / norm(P, ord=1)
    _Q = Q / norm(Q, ord=1)
    _M = 0.5 * (_P + _Q)
    return 0.5 * (entropy(_P, _M) + entropy(_Q, _M))


#%%
def get_LocNum_jsd(raw_df, cloaked_df):
    # get number of distinct locations visited by an individual for raw trajectories
    # interetsed in distinct locations only --> drop noisy clusters and nans
    clusters_raw = raw_df.dropna(subset='cluster_id') 
    clusters_raw_nnc = clusters_raw.loc[clusters_raw['cluster'] != -1]
    # LocNum: count number of distinct locations by user
    LocNum_raw = clusters_raw_nnc.groupby(['uid'])['cluster_id'].nunique().to_frame().reset_index()
    LocNum_raw.rename(columns={'cluster_id': 'LocNum_raw'}, inplace=True)

    # get number of distinct locations visited by an individual for cloaked trajectories
    grouped_c = cloaked_df.groupby(['method']) 
    LocNum_list = []
    jsd_list = []
    for key, group in grouped_c:
        print(key) # method
        #print(group) # df of each method
        clusters_cloaked = group.dropna(subset='cluster_id') 
        clusters_cloaked_nnc = clusters_cloaked.loc[clusters_cloaked['cluster'] != -1]
        # LocNum: count number of distinct locations by user
        LocNum_cloaked = clusters_cloaked_nnc.groupby(['uid'])['cluster_id'].nunique().to_frame().reset_index()
        LocNum_cloaked.rename(columns={'cluster_id': 'LocNum_cloaked'}, inplace=True)

        # join cloaked data to raw data based on uid, keep all stops from raw data
        LocNum = LocNum_raw.merge(LocNum_cloaked, on='uid', how='left')
        LocNum['method'] = key
        print(len(LocNum_raw) == len(LocNum), 'expected True')
        # safe to list
        LocNum_list.append(LocNum)

        # get JSD
        jsd_LocNum = JSD(LocNum.LocNum_raw, LocNum.LocNum_cloaked)
        # save JSD
        jsd_duration_df = pd.DataFrame([[key, jsd_LocNum]],columns=['cloaking_method','JSD_duration'])
        jsd_list.append(jsd_duration_df)

    LocNum_df = pd.concat(LocNum_list)
    jsd_df = pd.concat(jsd_list)  
    return(LocNum_df, jsd_df)


#%%
LocNum_df, LocNum_jsd = get_LocNum_jsd(t_2193_sig_desc, cloaked)

print(LocNum_jsd)
LocNum_df
#%% save to csv
today=date.today()
LocNum_df.to_csv(f'Output_Cloaking_top100_alltime/metrics/DistLoc_byuid/A_1_8_03_top100_ftdf_150kmh_nf_distloc_LocNum_{today}.csv', index=False) 
LocNum_jsd.to_csv(f'Output_Cloaking_top100_alltime/metrics/DistLoc_byuid/A_1_8_03_top100_ftdf_150kmh_nf_distloc_LocNum_jsd_{today}.csv', index=False) 

