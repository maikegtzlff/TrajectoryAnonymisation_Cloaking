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
#os.chdir('C:/Users/Anaconda/OneDrive - The University of Auckland/DataProcessing/CopyOfHDrive_280423/')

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
# akl_ti = pd.read_csv(''Output/Filtering/A_20_28_04_timedifference.csv') 
