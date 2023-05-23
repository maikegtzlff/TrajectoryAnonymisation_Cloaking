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
# r_trajectory_noisefiltered = pd.read_csv('Output/Clustering/StopDetection/trajectory_noisefiltered_A_20_28_04.csv') 
# load data
akl = pd.read_csv("H:/DataProcessing/MovementAnonymisation/raw_data/A_20_28_04_datetime.csv")
akl.head() # no trajectory id
#%% datetime
akl['datetime_nz_dt'] = pd.to_datetime(akl['datetime_nz'])
akl.dtypes



#%% distributions of activities per user per week (number of trajectory point)
# data from 2020-04-20 to 2020-04-28
# wcount = akl.groupby(["hashed_id"]).count()
# wcount_n = wcount[['nzl']].copy()
# wcount_n.rename(columns = {'nzl':'n'}, inplace = True)
# wcount_n.sort_values('n', ascending=False)

#print('number of users in data sample', wcount_n.nunique())
#print('minimum number of trajectory points by a user', wcount_n.min())
#print('maximum number of trajectory points by a user', wcount_n.max())

wcount_n = akl.hashed_id.value_counts().to_frame() # points per user 
wcount_p = akl.hashed_id.value_counts(normalize=True).to_frame() # contribution to data sample by user

print('number of users in data sample', akl.hashed_id.nunique())

#%%
wcount_d = wcount_n.describe()

#%%
wcount_n.hist()
plt.title("Distribution of trajectory points by user")
plt.xlabel("trajectory points per user")
plt.xticks(rotation=0)
plt.ylabel("Frequency")
plt.show()

print(f"Skewness: {wcount_n['count'].skew()}")
print(f"Kurtosis: {wcount_n['count'].kurt()}")


#%%
ax = wcount_n.plot.hist(bins=100, alpha=0.5)
plt.title("Distribution of trajectory points by user")
plt.xlabel("trajectory points per user")
plt.xticks(rotation=0)
plt.ylabel("Frequency")
plt.show()

#%% adjusted 
ax = wcount_n.plot.hist(bins=100, alpha=0.5)
plt.title("Distribution of trajectory points by user - adjusted")
plt.xlabel("trajectory points per user")
plt.xticks(rotation=0)
plt.ylabel("Frequency")
plt.xlim(1,2000) # setting limits for counts / not including outliers
plt.show()



#%% distributions of time intervales between trajectory points per user 

#%% time intervals between trajectory points
# sort trajectory points by user and datetime
akl_id_s = akl.sort_values(by=["hashed_id", "unix_timestamp"], ascending = [True, True])
akl_id_s.head()
# calculate time difference
akl_id_d = akl_id_s
# akl_id_d['Time_diff_m'] = akl_id_d["datetime_nz_dt"].diff().apply(lambda x: x/np.timedelta64(1, 'm')).fillna(0).astype('int64') # difference between rows in minutes
# akl_id_d['Time_diff_s'] = akl_id_d["datetime_nz_dt"].diff().apply(lambda x: x/np.timedelta64(1, 's')).fillna(0).astype('int64') # difference between rows in seconds
akl_id_d['time_diff_s'] = akl_id_d["unix_timestamp"].diff() # difference in seconds, based on unix timestamp
akl_id_d.head()

# find duplicates
akl_id_dd = akl_id_d
akl_id_dd['hashed_id_d'] = akl_id_dd.hashed_id.duplicated()# locate change in hashed_id, df is sorted by hashed_id and datetime
akl_id_dd.head()
# difference between trajectory points is only valid for the same user, therefore replace invalid time differences with NaN
akl_id_dd["time_diff_s_id"] = np.where(akl_id_dd["hashed_id_d"] == False, np.NaN,akl_id_dd["time_diff_s"])
akl_id_dd

#%% tidy up df
akl_ti = akl_id_dd.drop(columns=["datetime_nz", "time_diff_s", "hashed_id_d"])
akl_ti
# save as csv
akl_ti.to_csv('Output/Filtering/A_20_28_04_timedifference.csv', index=False)  


#%% calculate distributions of time intervals between trajectory points
# load data
akl_ti = pd.read_csv('Output/Filtering/A_20_28_04_timedifference.csv') 


#%% for the full data sample
akl_ti_d = akl_ti["time_diff_s_id"].describe()
akl_ti_d.hist()
ax = akl_ti_d.plot.hist(bins=100, alpha=0.5)
plt.title("Distribution of timeintervals between trajectory points")
plt.xlabel("time interval in seconds")
plt.xticks(rotation=0)
plt.ylabel("Frequency")
plt.show()

#print(f"Skewness: {akl_ti_d['time_diff_s_id'].skew()}")
#print(f"Kurtosis: {akl_ti_d['time_diff_s_id'].kurt()}")

print('mean: ', float(2.076800e+03))
akl_ti_d



#%%
# get median time interval per user
akl_ti_m = akl_ti.groupby(["hashed_id"])["time_diff_s_id"].median() 
akl_ti_m
akl_ti_m_df = akl_ti_m.to_frame()
# some hashed_id have NaN for median - why? only one data point per user? hence only NaN values as time interval?
akl_ti_m_nan = akl_ti_m_df[akl_ti_m_df['time_diff_s_id'].isna()] # 26,085 rows with NaN, out of 42,402 unique ids
akl_ti_m_nan

# list of hashed_id with NaN median
akl_ti_m_nan_id = akl_ti_m_nan.reset_index() # to get hashed_id column
akl_ti_m_nan_list = akl_ti_m_nan_id["hashed_id"].values.tolist()
# hashed_id with NaN median in akl_ti 
akl_ti_m_ = akl_ti[akl_ti['hashed_id'].isin(akl_ti_m_nan_list)] # 26085  rows
akl_ti_m_["time_diff_s_id"].unique() # all NaN for time_diff_s_id



#%% tidy up df
akl_ti_m_df_ = akl_ti_m_df.reset_index() # to get hashed_id column
akl_ti_m_df_.rename(columns = {'time_diff_s_id':'median_time_diff_s_id'}, inplace = True) # rename time_diff column to represent median
akl_ti_m_df_

# look at distribution of median time intervals by user
akl_ti_m_df_.describe()

akl_ti_count_n = akl_ti_m_df_.median_time_diff_s_id.value_counts().to_frame() # count of median time intervals 
akl_ti_count_p = akl_ti_m_df_.median_time_diff_s_id.value_counts(normalize=True).to_frame() # %

print('count: ', akl_ti_count_n)
print('percentage: ', akl_ti_count_p)


#%% count of median time difference between trajectory points (by user)
akl_ti_count_n_t = akl_ti_count_n.reset_index() # to get median_time_diff_s_id column
akl_ti_count_n_t_s = akl_ti_count_n_t.sort_values('median_time_diff_s_id', ascending=True) # the lower the median time the better
akl_ti_count_n_t_s

#%%
akl_ti_count_n_t_s["median_time_diff_s_id"].hist()
plt.title("Distribution of time intervals between trajectory points by user")
plt.xlabel("median seconds between points by user")
plt.xticks(rotation=0)
plt.ylabel("Frequency")
plt.show()

print(f"Skewness: {akl_ti_count_n_t_s['median_time_diff_s_id'].skew()}")
print(f"Kurtosis: {akl_ti_count_n_t_s['median_time_diff_s_id'].kurt()}")



#%% look at median time difference of 0 seconds between trajectory points
akl_ti_m_df_m0 = akl_ti_m_df_.loc[akl_ti_m_df_.median_time_diff_s_id == 0] # subset dataframe for unique user id
akl_ti_m_df_m0


akl_ti_m_df_m0_list = akl_ti_m_df_m0["hashed_id"].values.tolist()
# hashed_id with NaN median in akl_ti 
akl_ti_m0 = akl_ti[akl_ti['hashed_id'].isin(akl_ti_m_df_m0_list)] # 527381   rows
akl_ti_m0
#akl_ti_m0["time_diff_s_id"].unique() # all NaN for time_diff_s_id





#%% get standard deviation for each user
akl_ti_std = akl_ti.groupby(['hashed_id'])['time_diff_s_id'].std()
akl_ti_std
#%% tidy up std df
akl_ti_std_df = akl_ti_std.to_frame()
akl_ti_std_df_ = akl_ti_std_df.reset_index() # to get hashed_id column
akl_ti_std_df_.rename(columns = {'time_diff_s_id':'stdv_time_diff_s_id'}, inplace = True) # rename time_diff column to represent median
akl_ti_std_df_

#%%
# look at distribution of standard deviation of time intervals by user
akl_ti_std_df_.describe()

akl_ti_std_df__count_n = akl_ti_std_df_.stdv_time_diff_s_id.value_counts().to_frame() # count of median time intervals 
akl_ti_std_df__count_p = akl_ti_std_df_.stdv_time_diff_s_id.value_counts(normalize=True).to_frame() # %

akl_ti_std_df__count_n
akl_ti_std_df__count_p

#%%
akl_ti_std_df__count_n_t = akl_ti_std_df__count_n.reset_index() # to get stdv_time_diff_s_id column
akl_ti_std_df__count_n_t_s = akl_ti_std_df__count_n_t.sort_values('stdv_time_diff_s_id', ascending=True) # the lower the stdv time the better
akl_ti_std_df__count_n_t_s

akl_ti_std_df__count_n_t_s["stdv_time_diff_s_id"].hist()
plt.title("Distribution of stdv of time intervals between trajectory points by user")
plt.xlabel("stdv of seconds between points by user")
plt.xticks(rotation=0)
plt.ylabel("Frequency")
plt.show()

print(f"Skewness: {akl_ti_std_df__count_n_t_s['stdv_time_diff_s_id'].skew()}")
print(f"Kurtosis: {akl_ti_std_df__count_n_t_s['stdv_time_diff_s_id'].kurt()}")


#%% tidy up std df
akl_ti_std_df = akl_ti_std.to_frame()
akl_ti_std_df_ = akl_ti_std_df.reset_index() # to get hashed_id column
akl_ti_std_df_.rename(columns = {'time_diff_s_id':'stdv_time_diff_s_id'}, inplace = True) # rename time_diff column to represent median
akl_ti_std_df_



#%% get mean for each user
akl_ti_mean = akl_ti.groupby(['hashed_id'])['time_diff_s_id'].mean()
akl_ti_mean

# tidy up df
akl_ti_mean_df = akl_ti_mean.to_frame()
akl_ti_mean_df_ = akl_ti_mean_df.reset_index() # to get hashed_id column
akl_ti_mean_df_.rename(columns = {'time_diff_s_id':'mean_time_diff_s_id'}, inplace = True) # rename time_diff column to represent median
akl_ti_mean_df_

akl_ti_mean_df_.describe()

akl_ti_mean_df_count_n = akl_ti_mean_df_.mean_time_diff_s_id.value_counts().to_frame() # count of mean time intervals 
akl_ti_mean_df_count_p = akl_ti_mean_df_.mean_time_diff_s_id.value_counts(normalize=True).to_frame() # %

akl_ti_mean_df_count_n
akl_ti_mean_df_count_p

# describe disrtibution of mean
akl_ti_mean_df_count_n_t = akl_ti_mean_df_count_n.reset_index() # to get mean_time_diff_s_id column
akl_ti_mean_df_count_n_t_s = akl_ti_mean_df_count_n_t.sort_values('mean_time_diff_s_id', ascending=True) # the lower the stdv time the better
akl_ti_mean_df_count_n_t_s

akl_ti_mean_df_count_n_t_s["mean_time_diff_s_id"].hist()
plt.title("Distribution of mean of time intervals between trajectory points by user")
plt.xlabel("mean of seconds between points by user")
plt.xticks(rotation=0)
plt.ylabel("Frequency")
plt.show()

print(f"Skewness: {akl_ti_mean_df_count_n_t_s['mean_time_diff_s_id'].skew()}")
print(f"Kurtosis: {akl_ti_mean_df_count_n_t_s['mean_time_diff_s_id'].kurt()}")



#%% get min and max time intervals per user.
akl_ti_min = akl_ti.groupby(['hashed_id'])['time_diff_s_id'].min()
akl_ti_min

# tidy up df
akl_ti_min_df = akl_ti_min.to_frame()
akl_ti_min_df_ = akl_ti_min_df.reset_index() # to get hashed_id column
akl_ti_min_df_.rename(columns = {'time_diff_s_id':'min_time_diff_s_id'}, inplace = True) # rename time_diff column to represent median
akl_ti_min_df_

akl_ti_max = akl_ti.groupby(['hashed_id'])['time_diff_s_id'].max()
akl_ti_max

akl_ti_max_df = akl_ti_max.to_frame()
akl_ti_max_df_ = akl_ti_max_df.reset_index() # to get hashed_id column
akl_ti_max_df_.rename(columns = {'time_diff_s_id':'max_time_diff_s_id'}, inplace = True) # rename time_diff column to represent median
akl_ti_max_df_

# merge min and max df
akl_ti_minmax = pd.merge(akl_ti_min_df_, akl_ti_max_df_)
akl_ti_minmax

# add column for range
akl_ti_minmax['range_s'] = akl_ti_minmax['max_time_diff_s_id'] - akl_ti_minmax['min_time_diff_s_id']
akl_ti_minmax



#%% merge mean, median and standard information df
# mean: akl_ti_mean_df_
# median: akl_ti_m_df_
# std: akl_ti_std_df_
# min & max : akl_ti_minmax

akl_minmax_mean = pd.merge(akl_ti_minmax, akl_ti_mean_df_)
akl_ti_median_stdv = pd.merge(akl_ti_m_df_, akl_ti_std_df_)

akl_ti_s = pd.merge(akl_minmax_mean, akl_ti_median_stdv)

akl_ti_s_s = akl_ti_s.sort_values('mean_time_diff_s_id', ascending=True)
akl_ti_s_s





#%% get mode 
akl_ti_mode = akl_ti.groupby(['hashed_id'])['time_diff_s_id'].agg(pd.Series.mode)
akl_ti_mode
# can have multiple modes [19, 20]
# some have no mode? empty: []
# no mode when no value is repeated...
#%%
akl_ti_mode_m = akl_ti.groupby(['hashed_id'])['time_diff_s_id'].apply(pd.Series.mode) # row for each mode
akl_ti_mode_m
# %%
