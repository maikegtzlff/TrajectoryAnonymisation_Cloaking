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




##### did not use duplicated function appropriately #####
#%% identify duplicate timestamps of users
akl_td_id_index_timestampd = akl_td_id_index
akl_td_id_index_timestampd['datetime_d'] = akl_td_id_index_timestampd.datetime_nz_dt.duplicated()

akl_td_id_index_timestampd['str_datetime_nz_dt'] = akl_td_id_index_timestampd['datetime_nz_dt'].astype(str)
akl_td_id_index_timestampd['str_datetime_nz_dt_d'] = akl_td_id_index_timestampd.str_datetime_nz_dt.duplicated()

akl_td_id_index_timestampd
# does not work as expected. identified duplicate when there is none.

#%% reset index, see if duplicated function works correctly now
akl_td_id_index_s = akl_td_id_index.sort_values(by=["hashed_id", "unix_timestamp"], ascending = [True, True])
akl_td_id_index_s # same order as before
#%%
akl_td_id_index_s_i = akl_td_id_index_s.reset_index() # to have an index in correct order
akl_td_id_index_s_i
#%% find duplicates
akl_td_id_index_s_i_d = akl_td_id_index_s_i
akl_td_id_index_s_i_d['unix_d'] = akl_td_id_index_timestampd.unix_timestamp.duplicated()
akl_td_id_index_s_i_d

#####

#%% find duplicates of user id and timestamp combination
akl_td_id_index_sub = akl_td_id_index
akl_td_id_index_sub['sub_duplicated'] = akl_td_id_index_sub.duplicated(subset = ['hashed_id', 'unix_timestamp']) # must be exact the same in both columns
akl_td_id_index_sub
#%%
akl_td_id_index_sub.sub_duplicated.unique()


#%% including the geometry in the subset
akl_td_id_index_sub['sub_geom_duplicated'] = akl_td_id_index_sub.duplicated(subset = ['hashed_id', 'unix_timestamp', 'geom']) # must be exact the same in both columns
akl_td_id_index_sub
#%%
akl_td_id_index_sub.sub_duplicated.unique()

#%% compare number of True duplicates identified with 2 vs 3 subsets
subset_t_id = akl_td_id_index_sub.loc[(akl_td_id_index_sub['sub_duplicated'] == True)]
subset_t_id_geom = akl_td_id_index_sub.loc[(akl_td_id_index_sub['sub_geom_duplicated'] == True)]
print('Number of duplicates based on id and timestamp: ', subset_t_id.shape[0])
print('Number of duplicates based on id, timestamp and geometry: ', subset_t_id_geom.shape[0])
#Number of duplicates based on id and timestamp:  994169
#Number of duplicates based on id, timestamp and geometry:  55

