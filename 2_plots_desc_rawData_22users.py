#%%
# set wd
#os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.chdir('/Users/maikegatzlaff/Library/CloudStorage/OneDrive-TheUniversityofAuckland/DataProcessing/MovementAnonymisation/Cloaking_top100_alltime/')
#%%
import matplotlib
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import seaborn as sns
plt.style.use('ggplot')

#%% GET RAW ROG
t_2193_sig_desc = pd.read_csv('Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_significantLocations_incrawcharacteristics.csv')  
t_2193_sig_desc_gdf = gpd.GeoDataFrame(
    t_2193_sig_desc, geometry=gpd.points_from_xy(t_2193_sig_desc.lng, t_2193_sig_desc.lat), crs='EPSG:4326'
)
t_2193_sig_desc_gdf['datetime_gmt_'] = pd.to_datetime(t_2193_sig_desc_gdf['unix_timestamp'], unit='s') 
t_2193_sig_desc_gdf['datetime_gmt_tz_'] = t_2193_sig_desc_gdf['datetime_gmt_'].dt.tz_localize('UTC')
t_2193_sig_desc_gdf['datetime'] = t_2193_sig_desc_gdf['datetime_gmt_tz_'].dt.tz_convert('Pacific/Auckland') # works, start and end time in local time

t_2193_sig_desc_tdf = skmob.TrajDataFrame(t_2193_sig_desc_gdf, latitude='lat', longitude = 'lng', datetime='datetime', user_id='uid', trajectory_id='tid', crs={'init':'epsg:4326'}) 

# get radius of gyration - skmob
from skmob.measures.individual import radius_of_gyration # computes radius of gyration for each user in km
rg_df_raw = radius_of_gyration(t_2193_sig_desc_tdf)
rg_df_raw.head()

#%%
#%%
print(round(rg_df_raw.rg_raw.min(),2)) # 5.8
print(round(rg_df_raw.rg_raw.max(),2)) # 245.51
print(round(rg_df_raw.rg_raw.median(),2)) # 40.56
#%%
fig, ax = plt.subplots()
sns.histplot(data=rg_df_raw, x='rg_raw', ax=ax, binwidth=5)
ax.set_xlim(0, 100)
ax.set(xlabel='Radius of gyration (km) by an individual')
ax.text(0.425, 0.98, f'median: {round(rg_df_raw.rg_raw.median(),2)}km', ha="left", va="top", transform=ax.transAxes, color = 'black')
plt.axvline(x=rg_df_raw.rg_raw.median(), color='black', linestyle='--')
for axis in [ax.xaxis, ax.yaxis]:
    axis.set_major_locator(ticker.MaxNLocator(integer=True))






#%%
len(t_2193_sig_desc) # number of trajectory points
#%%
t_2193_sig_desc.groupby(['stop_segment'])['nzl'].count() # number of stop segments

#%%
t_2193_sig_desc.tid.nunique()
#%%
t_2193_sig_desc.uid.nunique()


#%%
print(t_2193_sig_desc.datetime_akl_tz.min())
print(t_2193_sig_desc.datetime_akl_tz.max())

#%%
t_2193_sig_desc.columns

#%%
t_2193_sig_desc['dataSample'].unique()


#%% trajectory sampling rate and trajectory length: one record per tid
# drop tid duplicates
t_2193_sig_desc_tid = t_2193_sig_desc.drop_duplicates(subset=['tid']) 
print(len(t_2193_sig_desc) - len(t_2193_sig_desc_tid))

#%%
print(t_2193_sig_desc_tid.traj_sampling_s.min())
print(t_2193_sig_desc_tid.traj_sampling_s.max())
print(t_2193_sig_desc_tid.traj_sampling_s.median())
#%%
# histogram without outliers
fig, ax = plt.subplots()
sns.histplot(data=t_2193_sig_desc_tid, x='traj_sampling_s', ax=ax, binwidth=5)
plt.axvline(x=t_2193_sig_desc_tid.traj_sampling_s.median(), color='black', linestyle='--')
ax.text(0.28, 0.98, f'median: {int(round(t_2193_sig_desc_tid.traj_sampling_s.median(),0))}s', ha="left", va="top", transform=ax.transAxes, color = 'black')
ax.ticklabel_format(style='plain', axis='y')
ax.set_xlim(0, 120)
ax.set(xlabel='trajectory sampling interval in seconds')
# add thousands seperator
ax.get_yaxis().set_major_formatter(
matplotlib.ticker.FuncFormatter(lambda x, p: format(int(x), ',')))



#%%
print(round(t_2193_sig_desc_tid.t_l_m.min(),2))
print(round(t_2193_sig_desc_tid.t_l_m.max(),2))
print(round(t_2193_sig_desc_tid.t_l_m.median(),2))

#sns.histplot(data=t_2193_sig_desc, x='t_l_m')
fig, ax = plt.subplots()
sns.histplot(data=t_2193_sig_desc_tid, x='traj_length_km', ax=ax, binwidth = 10) #, kde=True)
ax.set(xlabel='Trajectory length (km)')
ax.set_xlim(0, 300)
ax.text(0.2, 0.98, f'median: {round(t_2193_sig_desc_tid.traj_length_km.median(),1)}km', ha="left", va="top", transform=ax.transAxes, color = 'black')
plt.axvline(x=t_2193_sig_desc_tid.traj_length_km.median(), color='black', linestyle='--')
# add thousands seperator
ax.get_yaxis().set_major_formatter(
matplotlib.ticker.FuncFormatter(lambda x, p: format(int(x), ',')))



