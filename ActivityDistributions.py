#%%%
import pandas as pd
import numpy as np

import matplotlib.pyplot as plt
from matplotlib import rcParams
#import seaborn as sns

plt.style.use("ggplot")
rcParams['figure.figsize'] = (12, 6)

#%%
# r_trajectory_noisefiltered = pd.read_csv('Output/Clustering/StopDetection/trajectory_noisefiltered_A_20_28_04.csv') 
# load data
akl = pd.read_csv("H:/DataProcessing/MovementAnonymisation/raw_data/A_20_28_04_datetime.csv")

#%% 
akl.head() # no trajectory id

#%% distributions
# distributions of activities per user per week (number of trajectory point)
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

#%%
# time intervals between trajectory points

