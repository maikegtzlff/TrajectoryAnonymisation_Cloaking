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
akl = pd.read_csv("H:/DataProcessing/MovementAnonymisation/raw_data/A_20_28_04_datetime.csv")
akl.head() # no trajectory id

#%% datetime
akl['datetime_nz_dt'] = pd.to_datetime(akl['datetime_nz'])
akl.dtypes


#### calculate time between consecutive trajectory points ####
#%% time intervals between trajectory points
# order trajectory points by user and timestamp - interested in calculating the difference between consecutive points by user
akl_s = akl.sort_values(by=["hashed_id", "unix_timestamp"], ascending = [True, True])
akl_s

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

#%% scatterplot: total number of points vs median time difference between trajectory points (by user)

import matplotlib.pyplot as plt
plt.scatter(x= akl_ti_descstats['median_time_diff_s_id'], y= akl_ti_descstats['n'], alpha=0.5)
plt.title("total trajectory points vs median time between trajectory points by user id")
plt.xlabel('median time between trajectory points')
plt.ylabel('total number of trajectory points')
plt.show()

#%%
#### write to csv ####
akl_ti_descstats_ = akl_ti_descstats.loc[(akl_ti_descstats['n'] != 1)] # remove users with only one point in df (cause NaN means etc)
akl_ti_descstats_
#akl_ti_descstats_.to_csv('Output/Filtering/A_20_28_04_descriptivestatistics.csv', index=False)
akl_ti_descstats = pd.read_csv('Output/Filtering/A_20_28_04_descriptivestatistics.csv') 


#%% min and max median, standard deviation
akl_ti_median_df_id.describe()
# min 1 sec median time difference between points
# max 668229 sec median time difference between points
# stdv 62850.324561

#%%
#### distribution of median time between consecutive trajectory points ####
#%%
akl_ti_descstats # 140,103 users
# only interested in uers with at least 70 trajectory points
akl_ti_descstats_o70 = akl_ti_descstats.loc[(akl_ti_descstats['n'] >= 70)]
akl_ti_descstats_o70 # 38,598 users

#%% scatterplot: total number of points vs median time difference between trajectory points (by user)
import matplotlib.pyplot as plt
plt.scatter(x= akl_ti_descstats_o70['median_time_diff_s_id'], y= akl_ti_descstats_o70['n'], alpha=0.5)
plt.title("total trajectory points vs median time between trajectory points by user (users with at least 70 trajectory points)")
plt.xlabel('median time between trajectory points')
plt.ylabel('total number of trajectory points')
plt.show()

#%%
akl_ti_descstats_o70.median_time_diff_s_id.max() # 14,155

#%% distribution of median time between points
bins = [0, 9, 15, 60, 180, 600, 900, 1800, 15000]
akl_ti_descstats_o70["median_time_diff_s_id"].hist(bins=bins)
#akl_ti_descstats_o70["median_time_diff_s_id"].hist(bins=np.arange(min(akl_ti_descstats_o70.median_time_diff_s_id), max(akl_ti_descstats_o70.median_time_diff_s_id) + 60, 60))
plt.title("Distribution of median of time intervals between trajectory points by users with at least 70 trajectory points")
plt.xlabel("median of seconds between points by user")
#plt.xticks(rotation=0)
plt.xticks(bins)
plt.ylabel("Frequency")
plt.xlim(0,1800) # setting limits for counts / not including outliers
#plt.ylim(0,4000) # setting limits for counts / not including outliers

plt.show()

#%%
print('min: ', akl_ti_descstats_o70.median_time_diff_s_id.min())
print('max: ', akl_ti_descstats_o70.median_time_diff_s_id.max())




#%%
akl_ti_mean_df_count_n = akl_ti_descstats_o70.mean_time_diff_s_id.value_counts().to_frame() # count of mean time intervals 
akl_ti_mean_df_count_p = akl_ti_descstats_o70.mean_time_diff_s_id.value_counts(normalize=True).to_frame() # %

print(akl_ti_mean_df_count_n)
print(akl_ti_mean_df_count_p)

# describe disrtibution of mean
akl_ti_mean_df_count_n_t = akl_ti_mean_df_count_n.reset_index() # to get mean_time_diff_s_id column
akl_ti_mean_df_count_n_t_s = akl_ti_mean_df_count_n_t.sort_values('mean_time_diff_s_id', ascending=True) # the lower the stdv time the better

akl_ti_mean_df_count_p_t = akl_ti_mean_df_count_p.reset_index() # to get mean_time_diff_s_id column
akl_ti_mean_df_count_p_t_s = akl_ti_mean_df_count_p_t.sort_values('mean_time_diff_s_id', ascending=True) # the lower the stdv time the better

#merge count and proportion df
akl_ti_mean_df_cp = pd.merge(akl_ti_mean_df_count_n_t_s, akl_ti_mean_df_count_p_t_s)
akl_ti_mean_df_cp
#%%
print(f"Skewness: {akl_ti_mean_df_count_n_t_s['mean_time_diff_s_id'].skew()}")
print(f"Kurtosis: {akl_ti_mean_df_count_n_t_s['mean_time_diff_s_id'].kurt()}")



#%%
#### standard deviation ####
akl_ti_descstats_o70["std_time_diff_s_id"].hist(bins=np.arange(min(akl_ti_descstats_o70.median_time_diff_s_id), max(akl_ti_descstats_o70.median_time_diff_s_id) + 60, 60))
plt.title("Distribution of stdv of time intervals between trajectory points by users with at least 70 trajectort points")
plt.xlabel("stdvv of time between points")
plt.xticks(rotation=0)
plt.ylabel("Frequency")
#plt.xlim(0,1300) # setting limits for counts / not including outliers
plt.show()

#### classify users based on median time between consecutive trajectory points ####
#%% classification of median time between trajectory points
akl_ti_descstats_o70_bins = akl_ti_descstats_o70
#bins = [0, 9, 15, 60, 180, 600, 900, 1800, 15000] # includes the edges
labels = ['< 10 s', '10 to 15 s', '16 to 60 s', '61 to 180 s', '181 to 600 s', '601 to 900 s', '901 to 1800 s', '1801 to 15000 s']
akl_ti_descstats_o70_bins['bin'] = pd.cut(x = akl_ti_descstats_o70_bins['median_time_diff_s_id'], bins = bins, labels = labels, include_lowest = True)
akl_ti_descstats_o70_bins
# <10 seconds intervals: very high quality (from GPS receivers, or apps focussed on tracking)

# < 30 seconds interval: high quality

# < 60 seconds interval: high quality

#%%
akl_td_nd # 23,877,229 rows
#%%
#### adding descriptive statistics information to trajectory points ####

# only keeep users from the descriptive statistics df (i.e. over 70 points per user, not two points collected at the same time for the same user)
# many-to-one, inner 
akl_bins = pd.merge(
    akl_td_nd, akl_ti_descstats_o70_bins, on=['hashed_id', 'hashed_id']
    )

akl_bins # 22,486,444 rows 

#%%
akl_bins.head()

#%% write to csv
akl_bins.to_csv('Output/Filtering/A_20_28_04_points_descriptivestatistics.csv', index=False)
#akl_bins = pd.read_csv('Output/Filtering/A_20_28_04_points_descriptivestatistics.csv') 