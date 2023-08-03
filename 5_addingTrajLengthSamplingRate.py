#%%
import pandas as pd
import numpy as np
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
#%%
t_l_sr = pd.read_csv('Output_280723/A_1_8_03_tid_length_samplingrate.csv')
print(t_l_sr.tid.nunique() - len(t_l_sr), 'expected 0, tid are unique') 
print(t.tid.nunique() - t_l_sr.tid.nunique(), 'expected 0, same number of unique tid')
t_l_sr 
#%% join info on trajectory length and sampling rate to df
t_desc = t.merge(t_l_sr, how='left', on='tid')
print(len(t) - len(t_desc), 'expected 0')
t_desc
#%%
