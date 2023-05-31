# %% load libraries and set wd
import skmob

import pandas as pd
import geopandas as gpd
import matplotlib as plt
import numpy as np

import os

# set working directory
os.chdir('H:/DataProcessing/MovementAnonymisation/')
#os.chdir('C:/Users/Anaconda/OneDrive - The University of Auckland/DataProcessing/CopyOfHDrive_280423/')

os.getcwd()

#%%
trajectory_clusters_raw = trajectory_clusters
#%% load data
trajectory_clusters = pd.read_csv('Output/Clustering/A_20_28_04_descriptivestatistics_binstimedifference_top250_ftdf_150kmh_stops_clusters.csv')
trajectory_clusters['datetime_nz_dt_dt'] = pd.to_datetime(trajectory_clusters['datetime_nz_dt'])
trajectory_clusters['leaving_datetime_dt'] = pd.to_datetime(trajectory_clusters['leaving_datetime'])


print(trajectory_clusters.dtypes)
trajectory_clusters.head() # datetime_nz_dt_dt and leaving_datetime_dt


#%%
#trajectory_clusters['uid'].nunique() # 1,496 users
#user = trajectory_clusters['uid'].value_counts().idxmax() # user with thr most stops
#trajectory_clusters_i = trajectory_clusters.loc[trajectory_clusters.uid == user] # subset dataframe for unique user id
#trajectory_clusters_i
#df = trajectory_clusters_i

#%% ranking significance
#%% function for ranking
def get_ranking_points(df): # ranking based on the number of stay points in a cluster
    # calculate stop duraction
    df['stop_duration'] = (df['leaving_datetime_dt']-df['datetime_nz_dt_dt'])#.astype('timedelta64[s]')

    # classify data point as day or night
    df['hour'] = df['datetime_nz_dt_dt'].dt.hour
    df['day_night'] = np.where((df['hour'] >= 5) & (df['hour'] < 23), 'day', 'night')

    # count data points by day/ night time occurance by cluster
    df_daynight = df.groupby(['cluster_id', 'day_night']).count()
    df_daynight = df_daynight.reset_index() # to get cluster_id and day_night columns
    df_daynight = df_daynight[['cluster_id', 'day_night', 'uid']].copy() # only keep columns of interest
    df_daynight = df_daynight.rename(columns={'uid': 'n_daynight'}) # rename to meaningful column name

    # get cluster label
    df_daynight[['cluster', 'uid_drop']] = df_daynight['cluster_id'].str.split('_', expand=True) # split cluster id
    df_daynight = df_daynight.drop(columns=['uid_drop'])
    df_daynight['cluster'] = pd.to_numeric(df_daynight['cluster'])
    noise_label = df_daynight['cluster'].min() # get noise cluster (either -1 or -1.0)

    # remove noise cluster
    df_daynight_n = df_daynight[df_daynight.cluster != noise_label] 
    df_daynight_n.sort_values('n_daynight', ascending=False)


    # check if data frame is empty after removing noise clusters
    if not df_daynight_n.empty:
        # largest day and night time clusters
        df_daynight_n = df_daynight_n.set_index('cluster_id') # to keep cluster id

        df_top5 = df_daynight_n.groupby(by='day_night')['n_daynight'].nlargest(4) # returns 4 highest day and night time clusters
        df_top5 = df_top5.reset_index() # reset index to get cluster_id and day_night columns
        df_top5 = df_top5.rename(columns={'day_night': 'cluster_day_night'})

        # get rank
        df_top5 = df_top5.reset_index(names=['rank']) # reset index to get index as rank
        df_top5['rank'] = df_top5['rank'] + 1
        # only interested in the highest ranking night cluster
        df_top5 = df_top5.iloc[0:5] # highest ranked nighttime cluster will always be at index 4 (0-3 for day time clusters, night time clusters begin at index 4)
    
        # add top 5 information to trajectory df
        df_top5i = df.merge(df_top5, on='cluster_id', how='left')
   
        # only keep data points that are in the top 5 = remove NaNs after join
        df_top5i = df_top5i.dropna()

        return(df_top5i)

    else:
        print('only noisy clusters')


#%%
trajectory_clusters.columns.values # for empty df

#%% split df by uid
rnmb_trajectory_clusters = pd.DataFrame(columns = ['nzl', 'uid', 'lat', 'lng', 'unix_timestamp', 'geom', 'datetime',
       'datetime_nz_dt', 'n', 'min_time_diff_s_id', 'max_time_diff_s_id',
       'std_time_diff_s_id', 'mean_time_diff_s_id',
       'median_time_diff_s_id', 'bin_median_time_diff_s_id', 'geometry',
       'date', 'tid', 'leaving_datetime', 'cluster', 'cluster_id',
       'centroid', 'centroid_lng', 'centroid_lat', 'datetime_nz_dt_dt',
       'leaving_datetime_dt']) # empty df

for i in trajectory_clusters.uid.unique():
    print('user id:', i)
    trajectory_clusters_s = trajectory_clusters.loc[trajectory_clusters.uid == i] # subset dataframe for unique user id
    #print(trajectory_clusters_s)

    # get clusters
    ranked_custers = get_ranking_points(trajectory_clusters_s) 
    print(ranked_custers)
    
    rnmb_trajectory_clusters = pd.concat([rnmb_trajectory_clusters, ranked_custers]) # append trajectory_clusters_s to rnmb_trajectory_clusters

rnmb_trajectory_clusters.head()

#%%
rnmb_trajectory_clusters.uid.nunique() # 1,140 users
