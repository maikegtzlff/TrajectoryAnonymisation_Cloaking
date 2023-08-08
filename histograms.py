#%%
import os
import pandas as pd
import numpy as np

import matplotlib.pyplot as plt
from matplotlib import rcParams

from scipy import stats


plt.style.use('ggplot')
rcParams['figure.figsize'] = (12, 6)

# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')

#%%# load data
t_desc = pd.read_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_noisefiltered_ranked_trajlength_samplingrate.csv')

# add datetime
t_desc['datetime_akl_tz_dt'] = pd.to_datetime(t_desc['datetime_akl_tz']) 
print('currently no timezone assigned? ', t_desc['datetime_akl_tz_dt'].dt.tz)
t_desc['datetime_akl_tz_dt'] = t_desc['datetime_akl_tz_dt'].dt.tz_convert('Pacific/Auckland')
print('currently no timezone assigned? ', t_desc['datetime_akl_tz_dt'].dt.tz)
print(t_desc.dtypes)

t_desc.head()


#%% prep data
# should only have one sampling rate and trajectory length per trajectory id
# drop duplicate tids
t_desc.drop_duplicates(subset=['tid'], inplace=True)
t_desc.head()


#%% trajectory length
binwidth = 10
fig, ax = plt.subplots(1, figsize=(22,6))
#ax.set_facecolor('#1d1135')
n, bins, patches = plt.hist(t_desc.traj_length_km, color='#00467F', 
                            #bins='doane'
                            bins=range(min(t_desc['traj_length_km'].astype('int')), max(t_desc['traj_length_km'].astype('int')), binwidth)
                            )
#grid
ax.xaxis.grid() # horizontal lines
# ticks
xticks = [(bins[idx+1] + value)/2 for idx, value in enumerate(bins[:-1])]
xticks_labels = [ "{:.0f} to {:.0f}".format(value, bins[idx+1]) for idx, value in enumerate(bins[:-1])]
plt.xticks(xticks, labels = xticks_labels, fontsize=13, rotation=90)
ax.tick_params(axis='x', which='both',length=0)

#plt.title('Histogram of trajectory length\n', loc = 'left', fontsize = 20, c='w')
plt.xlabel('\nTrajectory length in km', fontsize=14)
plt.ylabel('Number of trajecories', fontsize=14)

plt.axvline(t_desc['traj_length_km'].median(), color='k', linestyle='dashed', linewidth=1)
min_ylim, max_ylim = plt.ylim()
plt.text(t_desc['traj_length_km'].median()*1.05, max_ylim*0.65, '{:.2f} km median trajectory length'.format(t_desc['traj_length_km'].median()), fontsize = 16)

plt.show()

#%% sampling rate
binwidth = 2
fig, ax = plt.subplots(1, figsize=(22,6))
#ax.set_facecolor('#1d1135')
n, bins, patches = plt.hist(t_desc.traj_sampling_s, color='#00467F', 
                            #bins='doane'
                            bins=range(min(t_desc['traj_sampling_s'].astype('int')), max(t_desc['traj_sampling_s'].astype('int')), binwidth)
                            )
#grid
ax.xaxis.grid() # horizontal lines
# ticks
xticks = [(bins[idx+1] + value)/2 for idx, value in enumerate(bins[:-1])]
xticks_labels = [ "{:.0f} to {:.0f}".format(value, bins[idx+1]) for idx, value in enumerate(bins[:-1])]
plt.xticks(xticks, labels = xticks_labels, fontsize=13, rotation=90)
ax.tick_params(axis='x', which='both',length=0)

#plt.title('Histogram of trajectory length\n', loc = 'left', fontsize = 20, c='w')
plt.xlabel('\nTrajectory sampling rate in seconds', fontsize=14)
plt.ylabel('Number of trajecories', fontsize=14)

plt.axvline(t_desc['traj_sampling_s'].median(), color='k', linestyle='dashed', linewidth=1)
min_ylim, max_ylim = plt.ylim()
plt.text(t_desc['traj_sampling_s'].median()*1.05, max_ylim*0.75, '{:.0f} sec median sampling rate'.format(t_desc['traj_sampling_s'].median()), fontsize = 16)

plt.xlim(0, 120)  

plt.show()


#%% scatterploot
plt.scatter(x= t_desc['traj_sampling_s'], y= t_desc['traj_length_km'], alpha=0.5, color='#00467F')
#plt.title('sampling rate vs trajectory length')
plt.ylabel('trajectory length in km')
plt.xlabel('sampling rate in seconds')
#import seaborn as sns
#sns.lmplot(x="traj_sampling_s", y="traj_length_km", data=t_desc)
r, p = stats.pearsonr(t_desc['traj_sampling_s'], t_desc['traj_length_km'])

plt.annotate('r = {:.2f}'.format(r), xy=(0.75, 0.9), xycoords='axes fraction', fontsize = 16)
plt.annotate('p value = {:.4f}'.format(p), xy=(0.75, 0.8), xycoords='axes fraction', fontsize = 16)

plt.show()

#%% scatterplot under 10 seconds sampling rate (median)
sr_u10 =t_desc.loc[(t_desc['traj_sampling_s'] <= 60)].copy()

plt.scatter(x= sr_u10['traj_sampling_s'], y= sr_u10['traj_length_km'], alpha=0.5, color='#00467F')
#plt.title('sampling rate vs trajectory length')
plt.ylabel('trajectory length in km')
plt.xlabel('sampling rate in seconds')
#import seaborn as sns
#sns.lmplot(x="traj_sampling_s", y="traj_length_km", data=t_desc)
r, p = stats.pearsonr(sr_u10['traj_sampling_s'], sr_u10['traj_length_km'])

plt.annotate('r = {:.2f}'.format(r), xy=(0.75, 0.9), xycoords='axes fraction', fontsize = 16)
plt.annotate('p value = {:.4f}'.format(p), xy=(0.75, 0.8), xycoords='axes fraction', fontsize = 16)

plt.show()