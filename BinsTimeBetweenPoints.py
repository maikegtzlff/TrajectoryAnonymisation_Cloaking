#%%% import libaries and set wd
import pandas as pd
import numpy as np

import matplotlib.pyplot as plt
from matplotlib import rcParams
#import seaborn as sns

plt.style.use("ggplot")
rcParams['figure.figsize'] = (12, 6)

# set working directory
os.chdir('H:/DataProcessing/MovementAnonymisation/')
#os.chdir('C:/Users/Anaconda/OneDrive - The University of Auckland/DataProcessing/CopyOfHDrive/MovementAnonymisation/')
os.getcwd()



#%% load data
# trajectory points
akl = pd.read_csv("H:/DataProcessing/MovementAnonymisation/raw_data/A_20_28_04_datetime.csv")
# datetime
akl['datetime_nz_dt'] = pd.to_datetime(akl['datetime_nz'])
#akl.dtypes
akl.head() # no trajectory id

#%%
# descriptive statistics of users
akl_ti_descstats = pd.read_csv('Output/Filtering/A_20_28_04_descriptivestatistics.csv') 
akl_ti_descstats

#%% removing median times under 600 seconds
akl_ti_descstats_u600 = akl_ti_descstats.loc[(akl_ti_descstats['median_time_diff_s_id'] <= 600)]
akl_ti_descstats_u600['median_time_diff_s_id'].max()

#%% removing trajectories with less than 70 points
akl_ti_descstats_u600_o70 = akl_ti_descstats_u600.loc[(akl_ti_descstats_u600['n'] >= 70)]
akl_ti_descstats_u600_o70.n.min()

#%%
print('number of trajectories:', akl_ti_descstats.shape[0])
print('number of trajectories with over 70 points and no more than 600 seconds between points (median): ', akl_ti_descstats_u600_o70.shape[0])

#%% create bins for median time difference between points
akl_ti_descstats_mbins = akl_ti_descstats_u600_o70
bins = [0, 9, 15, 60, 180, 300, 600] # includes the edges
labels = ['< 10 s', '10 to 15 s', '16 to 60 s', '61 to 180 s', '181 to 300 s', '301 to 600 s']
akl_ti_descstats_mbins['bin_median_time_diff_s_id'] = pd.cut(x = akl_ti_descstats_mbins['median_time_diff_s_id'], bins = bins, labels = labels, include_lowest = True)
print('number of trajectories with over 70 points and no more than 600 seconds between points (median): ', akl_ti_descstats_mbins.shape[0])
akl_ti_descstats_mbins.head()

#%% join descriptive information to each trajectory point
# only keep trajectory points from the akl_ti_descstats_mbins df
akl_ti = pd.merge(akl, akl_ti_descstats_mbins) # inner join
print('number of users', akl_ti.hashed_id.nunique())

#%%
akl_ti

#%%
akl_ti.to_csv('Output/Filtering/A_20_28_04_descriptivestatistics_binstimedifference.csv', index=False)
#akl_ti = pd.read_csv('Output/Filtering/A_20_28_04_descriptivestatistics_binstimedifference.csv') 
