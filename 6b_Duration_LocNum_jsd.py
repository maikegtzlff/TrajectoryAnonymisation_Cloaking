
#%%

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



#%% DURATION and LocNum
# BY UID!!!!!!!!!!!!!

def get_stop_duration_jsd(raw_df, cloaked_df):
    # get stop duration per stop for raw trajectories
    stops_raw = raw_df.dropna(subset='stop_segment_id_x') 
    stops_raw_id = stops_raw.drop_duplicates(subset=['stop_segment_id_x']) 
    # reduce df
    stops_raw_id_r = stops_raw_id[['stop_segment_id_x', 'stop_duration_s']].copy()
    stops_raw_id_r.rename(columns={'stop_duration_s': 'raw_stop_duration_s'}, inplace=True)

    # get stop duration per stop after cloaking
    grouped_c = cloaked_df.groupby(['method']) 
    jsd_list = []
    for key, group in grouped_c:
        print(key) # method
        #print(group) # df of each method
        stops_cloaked = group.dropna(subset='stop_segment_id_x') 
        # one stay point per stop id and method
        stops_cloaked_id = stops_cloaked.drop_duplicates(subset=['stop_segment_id_x']) 
        # reduce df
        stops_cloaked_id_r = stops_cloaked_id[['method', 'stop_segment_id_x', 'stop_duration_s']].copy()
        stops_cloaked_id_r.rename(columns={'stop_duration_s': 'cloaked_stop_duration_s'}, inplace=True)

        # join cloaked data to raw data based on stop_id, keep all stops from raw data
        # stop_segment_id_x ? see 4c_HomeWorkLocationProxy and 4d_RankingClusters
        duration = stops_raw_id_r.merge(stops_cloaked_id_r, on='stop_segment_id_x', how='left')
        print(len(stops_raw_id_r) == len(duration), 'expected True')

        # replace cloaked stops (nan) with 0 and add info on cloaking method
        duration['cloaked_stop_duration_s'] = duration['cloaked_stop_duration_s'].fillna(0)
        duration['method'] = duration['method'].fillna(key)

        # export to csv to calculate duration in R
        duration.to_csv(f'Output_Cloaking_top100_alltime/metrics/byuid/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_stopduration_{key}.csv', index=False)  


        # get JSD
        jsd_duration = JSD(duration.raw_stop_duration_s, duration.cloaked_stop_duration_s)
        # save JSD
        jsd_duration_df = pd.DataFrame([[key, jsd_duration]],columns=['cloaking_method','JSD_duration'])
        jsd_list.append(jsd_duration_df)

    jsd_df = pd.concat(jsd_list)  
    return(jsd_df)


#%%
get_stop_duration_jsd(t_2193_sig_desc, cloaked)


#%%
def get_LocNum_jsd(raw_df, cloaked_df):
    # get number of distinct locations visited by an individual for raw trajectories
    stops_raw = raw_df.dropna(subset='stop_segment_id_x') 
    stops_raw_id = stops_raw.drop_duplicates(subset=['stop_segment_id_x']) 
    # reduce df
    stops_raw_id_r = stops_raw_id[['uid','stop_segment_id_x']].copy()
    stops_raw_id_r.rename(columns={'stop_segment_id_x': 'LocNum_raw'}, inplace=True)
    # get number of distinct locations visited by an individual
    LocNum_raw = stops_raw_id_r.groupby(['uid'])['LocNum_raw'].count().to_frame().reset_index()

    # get number of distinct locations visited by an individual for cloaked trajectories
    grouped_c = cloaked_df.groupby(['method']) 
    jsd_list = []
    LocNum_list = []
    for key, group in grouped_c:
        print(key) # method
        #print(group) # df of each method
        stops_cloaked = group.dropna(subset='stop_segment_id_x') 
        # one stay point per stop id and method
        stops_cloaked_id = stops_cloaked.drop_duplicates(subset=['stop_segment_id_x']) 
        # reduce df
        stops_cloaked_id_r = stops_cloaked_id[['method','uid','stop_segment_id_x']].copy()
        stops_cloaked_id_r.rename(columns={'stop_segment_id_x': 'LocNum_cloaked'}, inplace=True)
        # get number of distinct locations visited by an individual
        LocNum_cloaked = stops_cloaked_id_r.groupby(['uid'])['LocNum_cloaked'].count().to_frame().reset_index()
        # join to raw df for  jsd
        LocNum = LocNum_raw.merge(LocNum_cloaked, on='uid', how='left')
        print(len(LocNum_raw) == len(LocNum), 'expected True')
        # add info on cloaking method
        LocNum['method'] = key
        # safe to list
        LocNum_list.append(LocNum)


        # get JSD
        jsd_LocNum = JSD(LocNum.LocNum_raw, LocNum.LocNum_cloaked)
        # save JSD
        jsd_LocNum_df = pd.DataFrame([[key, jsd_LocNum]],columns=['cloaking_method','JSD_LocNum'])
        jsd_list.append(jsd_LocNum_df)

    LocNum_df = pd.concat(LocNum_list)
    jsd_df = pd.concat(jsd_list)  
    return(LocNum_df, jsd_df)


#%%
LocNum_df, LocNum_jsd = get_LocNum_jsd(t_2193_sig_desc, cloaked)
print(LocNum_df.head)
LocNum_jsd
