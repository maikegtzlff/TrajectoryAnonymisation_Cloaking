#%%%
import pandas as pd
import numpy as np

import matplotlib.pyplot as plt
from matplotlib import rcParams
#import seaborn as sns

plt.style.use("ggplot")
rcParams['figure.figsize'] = (12, 6)

#%%
# set working directory
os.chdir('H:/DataProcessing/MovementAnonymisation/')
#os.chdir('C:/Users/Anaconda/OneDrive - The University of Auckland/DataProcessing/CopyOfHDrive/MovementAnonymisation/')

os.getcwd()

#%%
# load data
#akl = pd.read_csv("H:/DataProcessing/MovementAnonymisation/raw_data/A_20_28_04_datetime.csv")
akl.head() # no trajectory id

#%% datetime
akl['datetime_nz_dt'] = pd.to_datetime(akl['datetime_nz'])
akl.dtypes

#### calculate time between consecutive trajectory points ####
#%% time intervals between trajectory points
# order trajectory points by user and timestamp - interested in calculating the difference between consecutive points by user
akl_s = akl.sort_values(by=["hashed_id", "unix_timestamp"], ascending = [True, True])
akl_s.head()

#%% calculate difference between timestamps between rows
akl_td = akl_s
akl_td['time_diff_s'] = akl_td['unix_timestamp'].diff() # difference in seconds, because timestamp information is in seconds (unix)

#%% find duplicate hashed_id, to locate the change to a different hashed_id
akl_td_d = akl_td
akl_td_d['hashed_id_d'] = akl_td_d.hashed_id.duplicated()
# False = first time this value appears, not a duplicate
# False identifies the first point of a user in the data set
# True = duplicate value
# "not interested" in False, as this is is the first point of a user, there cannot be a time difference to a previous point
akl_td_d

#%% change time difference to NaN for the first point of every user
akl_td_id = akl_td_d
# difference between trajectory points is only valid for the same user, therefore replace invalid time differences with NaN
akl_td_id['time_diff_s_id'] = np.where(akl_td_id['hashed_id_d']==False, np.NaN, akl_td_id['time_diff_s'])
akl_td_id

#%%
min_td = akl_td_id.time_diff_s_id.min() # 0
len(akl_td_id[akl_td_id['time_diff_s_id'] == min_td]) # 994,169 trajectory points with 0 seconds o previous trajectory point 




# %%
#%%
akl_td_id_index = akl_td_id.reset_index() # to have an index in correct order
akl_td_id_index
#df.iloc[[2,3,6]]

#%% look at 0 sec differences
akl_td_id_index[akl_td_id_index['time_diff_s_id'] == min_td] # 0 sec difference not for consecutive points (i.e., index 198, 262,275, 350)

#%% look at one user
#akl_td_id_index[akl_td_id_index['hashed_id'] == '0001a91e6ad234fb523c019e7ad5b67423513aea'] # 621 trajectory points for this user
akl_td_id_index.loc[(akl_td_id_index['hashed_id'] == '0001a91e6ad234fb523c019e7ad5b67423513aea') & (akl_td_id_index['time_diff_s_id'] == min_td)] # 11 trajectory points with 0 seconds difference to previous point

#%% look at first trajectory point with 0 seconds difference
# index 198
akl_td_id_index.iloc[197:199]



#%% find duplicates of user id and timestamp combination
# only flag second occurnace and onwards as duplicate, first occurance will have a time difference to the previous point
akl_td_id_index_sub = akl_td_id_index
akl_td_id_index_sub['sub_duplicated'] = akl_td_id_index_sub.duplicated(keep = 'first', subset = ['hashed_id', 'unix_timestamp']) # must be exact the same in both columns
akl_td_id_index_sub

#%% including the geometry in the subset
#akl_td_id_index_sub['sub_geom_duplicated'] = akl_td_id_index_sub.duplicated(subset = ['hashed_id', 'unix_timestamp', 'geom']) # must be exact the same in both columns
#akl_td_id_index_sub
#%%
#akl_td_id_index_sub.sub_duplicated.unique()

#%% compare number of True duplicates identified with 2 vs 3 subsets
subset_t_id = akl_td_id_index_sub.loc[(akl_td_id_index_sub['sub_duplicated'] == True)]
#subset_t_id_geom = akl_td_id_index_sub.loc[(akl_td_id_index_sub['sub_geom_duplicated'] == True)]
print('Number of duplicates based on id and timestamp: ', subset_t_id.shape[0])
#print('Number of duplicates based on id, timestamp and geometry: ', subset_t_id_geom.shape[0])
#Number of duplicates based on id and timestamp:  994169
#Number of duplicates based on id, timestamp and geometry:  55
#look at points with same user id and timestamp 
subset_t_id
# subset_t_id.time_diff_s_id.unique()
# subset_t_id.sub_duplicated.unique()

#%% treat 0 sec time difference as outlier, remove from dataframe
akl_td_nd = akl_td_id_index_sub.loc[(akl_td_id_index_sub['sub_duplicated'] == False)] # keep trajectory points that only occur once per user and timestamp
akl_td_nd # 23877229 points

#%% check for 0 second time difference
# Check Column Contains a Value in DataFrame
TestForOSecTD = (akl_td_nd['time_diff_s_id'].isin([0])) 
TestForOSecTD.unique() # False, no 0 in column
#%% minimum time 
akl_td_nd.time_diff_s_id.min() # minimum time between consecutive trajectory points is 1 second



#### calculate median time between consecutive trajectory points for each user####
#%% remove trajectory points with NaN for time difference
akl_td_nd_nnan = akl_td_nd
akl_td_nd_nnan['time_diff_s_id_nnan']= akl_td_nd_nnan.time_diff_s_id.notnull()
akl_td_nd_nnan # only keep True

akl_td_nd_nnan_ = akl_td_nd_nnan.loc[(akl_td_nd_nnan['time_diff_s_id_nnan'] == True)]
akl_td_nd_nnan_ # 23,711,041 rows

#%%  min and max, standard deviation of time between points
print(akl_td_nd_nnan_.time_diff_s_id.describe())
print('std', float(1.460063e+04))
print('min', float(1.000000e+00), 'seconds')
print('max', float(6.825740e+05), 'seconds')

#%% min and max, standard deviation of time between points PER USER
akl_td_nd_nnan_min = akl_td_nd_nnan_.groupby(["hashed_id"])["time_diff_s_id"].min().to_frame().reset_index()
akl_td_nd_nnan_min.rename(columns = {'time_diff_s_id':'min_time_diff_s_id'}, inplace = True)

akl_td_nd_nnan_max = akl_td_nd_nnan_.groupby(["hashed_id"])["time_diff_s_id"].max().to_frame().reset_index()
akl_td_nd_nnan_max.rename(columns = {'time_diff_s_id':'max_time_diff_s_id'}, inplace = True)


akl_td_nd_nnan_std = akl_td_nd_nnan_.groupby(["hashed_id"])["time_diff_s_id"].std().to_frame().reset_index()
akl_td_nd_nnan_std.rename(columns = {'time_diff_s_id':'std_time_diff_s_id'}, inplace = True)


akl_td_nd_nnan_mean = akl_td_nd_nnan_.groupby(["hashed_id"])["time_diff_s_id"].mean().to_frame().reset_index()
akl_td_nd_nnan_mean.rename(columns = {'time_diff_s_id':'mean_time_diff_s_id'}, inplace = True)


akl_ti_median = akl_td_nd_nnan_.groupby(["hashed_id"])["time_diff_s_id"].median().to_frame().reset_index()
akl_ti_median.rename(columns = {'time_diff_s_id':'median_time_diff_s_id'}, inplace = True)

#%% total points by user
akl_ti_tpoints = akl.groupby(["hashed_id"]).count()
akl_ti_tpoints = akl_ti_tpoints[['nzl']].copy().reset_index()
akl_ti_tpoints.rename(columns = {'nzl':'n'}, inplace = True)

akl_ti_tpoints

#%% merge dfs
from functools import reduce
data_frames = [akl_ti_tpoints, akl_td_nd_nnan_min, akl_td_nd_nnan_max, akl_td_nd_nnan_std, akl_td_nd_nnan_mean, akl_ti_median]
akl_ti_descstats = reduce(lambda  left,right: pd.merge(left,right,on=['hashed_id'],
                                            how='outer'), data_frames)

akl_ti_descstats




#%%
# only interested in uers with at least 70 trajectory points
akl_ti_descstats_o70 = akl_ti_descstats.loc[(akl_ti_descstats['n'] >= 70)]
akl_ti_descstats_o70 # 38,598 users

#%%
#filter those with a median under 10 minutes
akl_ti_descstats_o70_u600 = akl_ti_descstats_o70.loc[(akl_ti_descstats_o70['median_time_diff_s_id'] <= 600)]
akl_ti_descstats_o70_u600 # 20,808 rows = users

#%%
#%%
#### classify users based on median time between consecutive trajectory points ####
# classification of median time between trajectory points
akl_ti_descstats_o70_u600_bins = akl_ti_descstats_o70_u600
bins = [0, 9, 15, 60, 180, 300, 600, 900, 1800, 15000] # includes the edges
labels = ['< 10 s', '10 to 15 s', '16 to 60 s', '61 to 180 s', '181 to 300 s', '301 to 600 s', '601 to 900 s', '901 to 1800 s', '1801 to 15000 s']
akl_ti_descstats_o70_u600_bins['bin'] = pd.cut(x = akl_ti_descstats_o70_u600_bins['median_time_diff_s_id'], bins = bins, labels = labels, include_lowest = True)

akl_ti_descstats_o70_u600_bins.head()



#%%
akl_ti_descstats_o70_u600_bins.hashed_id.nunique() # 20,808 users

#%%
akl_td_nd.hashed_id.nunique() # 166,188 users

# merge and only keep users from akl_ti_descstats_o70_u600_bins (20,808)
akl_bins = pd.merge(
    akl_td_nd, akl_ti_descstats_o70_u600_bins, on=['hashed_id', 'hashed_id']
    )
akl_bins.hashed_id.nunique() # 20,808

#%%
akl_bins_count = akl_bins.groupby(['bin', 'hashed_id']).count() # includes bins over 600, which have no data ...
akl_bins_count # 187,272 rows = 9 * 20,808

#%% remove bins over 600
akl_bins_count_index = akl_bins_count.reset_index() # to have an index in correct order
akl_bins_count_index.bin.unique()
#%% only keep data for bins under 600
bins_wanted = ['< 10 s', '10 to 15 s', '16 to 60 s', '61 to 180 s', '181 to 300 s', '301 to 600 s']
akl_bins_count_o70p_bu600s = akl_bins_count_index
akl_bins_count_o70p_bu600s['bin_u600s'] = (akl_bins_count_o70p_bu600s['bin'].isin(bins_wanted)) 

akl_bins_count_o70p_u600s = akl_bins_count_o70p_bu600s.loc[(akl_bins_count_o70p_bu600s['bin_u600s'] == True)]
akl_bins_count_o70p_u600s # 124,848 rows ( = 6 * 20,808)

#%% remove rows with 0 count
akl_bins_count_o70p_u600s_n0 = akl_bins_count_o70p_u600s.loc[akl_bins_count_o70p_u600s['median_time_diff_s_id'] != 0 ]
akl_bins_count_o70p_u600s_n0 # 20,808 rows#%%
akl_bins_count_o70p_u600s_n0.hashed_id.nunique()



#%% total points by user by bin
akl_bins_count_o70p_u600s_n0_tpoints = akl_bins_count_o70p_u600s_n0[['bin', 'hashed_id','nzl']].copy()
akl_bins_count_o70p_u600s_n0_tpoints.rename(columns = {'nzl':'n'}, inplace = True)
akl_bins_count_o70p_u600s_n0_tpoints



#%% keep top 250 users
akl_bins_count_o70p_u600s_n0_tpoints.bin.unique()
#%%
user_activity_count_b_top250 = [] # empty list
labels_u600s = ['< 10 s', '10 to 15 s', '16 to 60 s', '61 to 180 s', '181 to 300 s', '301 to 600 s']


for b in labels_u600s:
    
    print('getting id of top 250 users, bin: ', b)

    user_activity_count_n_b = akl_bins_count_o70p_u600s_n0_tpoints.loc[akl_bins_count_o70p_u600s_n0_tpoints.bin == b] # subset dataframe based on bin
    print('number of users: ', user_activity_count_n_b.shape[0])
    # only keep top 250 users
    user_activity_count_n_b_top250 = user_activity_count_n_b.head(250)
    
    # bin to list
    user_activity_count_n_b_top250_l = user_activity_count_n_b_top250['hashed_id'].values.tolist() 
    user_activity_count_b_top250.append(user_activity_count_n_b_top250_l) 

    print('length of list: ', len(user_activity_count_b_top250))

user_activity_count_b_top250

#%%
print('number of users representing each bin')
print(len(user_activity_count_b_top250[0]))
print(len(user_activity_count_b_top250[1]))
print(len(user_activity_count_b_top250[2]))
print(len(user_activity_count_b_top250[3]))
print(len(user_activity_count_b_top250[4]))
print(len(user_activity_count_b_top250[5]))


#%% select trajectory points based on user_id in list
akl_bins.hashed_id.nunique() # 20,808 users



#%% flatten list
list_user_activity_count_b_top250 = []
for inner_list in user_activity_count_b_top250:
    for element in inner_list:
        list_user_activity_count_b_top250.append(element)
print("The flattened list is:")
print(list_user_activity_count_b_top250)

#%%
akl_bins_top250_= akl_bins
akl_bins_top250_['user_top250'] = (akl_bins_top250_['hashed_id'].isin(list_user_activity_count_b_top250)) 

akl_bins_top250_.user_top250.unique() # should be 1500 true

#only keep True
akl_bins_top250 = akl_bins_top250_.loc[(akl_bins_top250_['user_top250'] == True)]
akl_bins_top250.hashed_id.nunique() # 1500 unique users


#%% count points by user (each user can only be in one bin)
test = akl_bins_top250.groupby(["hashed_id"]).count()
test.bin.min() # min 41... should be over 70...