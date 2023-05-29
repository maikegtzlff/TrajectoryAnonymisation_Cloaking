
#%%% import libaries and set wd
import pandas as pd
import numpy as np

import matplotlib.pyplot as plt
from matplotlib import rcParams
import seaborn as sns


# set working directory
os.chdir('H:/DataProcessing/MovementAnonymisation/')
#os.chdir('C:/Users/Anaconda/OneDrive - The University of Auckland/DataProcessing/CopyOfHDrive/MovementAnonymisation/')
os.getcwd()

#%% load data
#akl_ti = pd.read_csv('Output/Filtering/A_20_28_04_descriptivestatistics_binstimedifference.csv') 

#%% get count by bins
result = akl_ti.groupby(['bin_median_time_diff_s_id', 'hashed_id']).count()

result

#%% 
# get columns for hashed_id and bins

result_count = result[['nzl']].copy().reset_index() # to have an index in correct order and only one column of counts
result_count.rename(columns = {'nzl':'n_points_bins'}, inplace = True)
print('number of users: ', result_count.hashed_id.nunique())
result_count.head()

#%% remove 0 counts
result_count_NaN = result_count.replace(0, pd.np.nan)
result_count_NaN.head()

# drop NaN
result_count_NaN_r = result_count_NaN.dropna(subset='n_points_bins')
print('number of users: ', result_count_NaN_r.hashed_id.nunique())
result_count_NaN_r.head()


#%% get most active users by bin

# sort by bin and points per bin
result_count_NaN_r_s = result_count_NaN_r.sort_values(by=["bin_median_time_diff_s_id", "n_points_bins"], ascending = [False, False])
result_count_NaN_r_s.head()


#%%
#%% top 250 users PER BIN
user_activity_count_b_top250 = [] # empty list
labels = ['< 10 s', '10 to 15 s', '16 to 60 s', '61 to 180 s', '181 to 300 s', '301 to 600 s']


for b in labels:
    
    print('getting id of top 250 users, bin: ', b)

    user_activity_count_n_b = result_count_NaN_r_s.loc[result_count_NaN_r_s.bin_median_time_diff_s_id == b] # subset dataframe based on bin
    print('number of users: ', user_activity_count_n_b.shape[0])
    # only keep top 250 users
    user_activity_count_n_b_top250 = user_activity_count_n_b.head(250) 
    
    # bin to list
    user_activity_count_n_b_top250_l = user_activity_count_n_b_top250['hashed_id'].values.tolist() 
    user_activity_count_b_top250.append(user_activity_count_n_b_top250_l) 

    print('length of list: ', len(user_activity_count_b_top250))

user_activity_count_b_top250_flat = [item for sublist in user_activity_count_b_top250 for item in sublist] # flatten list of lists


#%% only keep top 250 users per bin
akl_ti_top250_bin_ = akl_ti

akl_ti_top250_bin = akl_ti_top250_bin_[akl_ti_top250_bin_['hashed_id'].isin(user_activity_count_b_top250_flat)]

print('number of unique users: ', akl_ti_top250_bin.hashed_id.nunique())
print('number of trajectory points in data sample: ', akl_ti_top250_bin.shape[0]) # 3,057,847

akl_ti_top250_bin.head()

#%%
akl_ti_top250_bin.median_time_diff_s_id.max()

#%%
akl_ti_top250_bin.to_csv('Output/Filtering/A_20_28_04_descriptivestatistics_binstimedifference_top250.csv', index=False)

