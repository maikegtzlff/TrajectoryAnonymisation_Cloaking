#%%
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')

#%%# load data
t = pd.read_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_noisefiltered_ranked.csv')

# add datetime
t['datetime_akl_tz_dt'] = pd.to_datetime(t['datetime_akl_tz']) 
print('currently no timezone assigned? ', t['datetime_akl_tz_dt'].dt.tz)
t['datetime_akl_tz_dt'] = t['datetime_akl_tz_dt'].dt.tz_convert('Pacific/Auckland')
print('currently no timezone assigned? ', t['datetime_akl_tz_dt'].dt.tz)
print(t.dtypes)

t.head()
#%% get info on trajectory length and sampling rate
t_l_sr = pd.read_csv('Output_280723/A_1_8_03_tid_length_samplingrate.csv')
print(t_l_sr.tid.nunique() - len(t_l_sr), 'expected 0, tid are unique') 
print(t.tid.nunique() - t_l_sr.tid.nunique(), 'expected 0, same number of unique tid')
t_l_sr 

#%%
#%% classify trajectory length
print(round(t_l_sr.traj_length_km.min(), 3))
print(round(t_l_sr.traj_length_km.median(), 2)) # 86, slides 73km
print(round(t_l_sr.traj_length_km.max(), 2)) # 424, slides 388km
print(round(t_l_sr.traj_length_km.std(), 2))

plt.hist(t_l_sr['traj_length_km'])
plt.axvline(t_l_sr['traj_length_km'].median(), color='k', linestyle='dashed', linewidth=1)
min_ylim, max_ylim = plt.ylim()
plt.text(t_l_sr['traj_length_km'].median()*1.1, max_ylim*0.9, 'Median: {:.2f}'.format(t_l_sr['traj_length_km'].median()))
plt.xlabel('trajectory length in km')
plt.ylabel('count')
plt.show() 


#%% classify sampling rates into over and under 60 seconds
print(round(t_l_sr.traj_sampling_s.min(), 3))
print(round(t_l_sr.traj_sampling_s.median(), 2)) # 10, slides 11
print(round(t_l_sr.traj_sampling_s.max(), 2)) 
print(round(t_l_sr.traj_sampling_s.std(), 2))

plt.hist(t_l_sr['traj_sampling_s'])
plt.axvline(t_l_sr['traj_sampling_s'].median(), color='k', linestyle='dashed', linewidth=1)
min_ylim, max_ylim = plt.ylim()
plt.text(t_l_sr['traj_sampling_s'].median()*1.25, max_ylim*0.96, 'Median: {:.2f}'.format(t_l_sr['traj_sampling_s'].median()))
plt.xlabel('trajectory sampling rate in seconds')
plt.ylabel('count')
plt.show() 

#%%
t_l_sr['tid_sampling_rate_u60s'] = np.where(t_l_sr['traj_sampling_s']<60, True, False)
t_l_sr.groupby(['tid_sampling_rate_u60s'])['tid'].count()


#%% join info on trajectory length and sampling rate to df
t_desc = t.merge(t_l_sr, how='left', on='tid')
print(len(t) - len(t_desc), 'expected 0')
t_desc

#%% save to csv
t_desc.to_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_noisefiltered_ranked_trajlength_samplingrate.csv', index=False)  

