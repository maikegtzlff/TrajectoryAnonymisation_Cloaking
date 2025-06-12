#%% 'raw' trajectories: noise filtered trajectories = traj_gdf_nf_a_2193
#%%time
traj_df_nf_a = pd.read_csv('output/UberNear/preprocessing/230524_150524_maike_test_all_noisefiltered.csv')

traj_gdf_nf_a = gpd.GeoDataFrame(traj_df_nf_a, geometry = gpd.points_from_xy(traj_df_nf_a.lng, traj_df_nf_a.lat), crs='EPSG:4326') 
traj_gdf_nf_a_2193 = traj_gdf_nf_a.to_crs(2193)
print(traj_gdf_nf_a_2193.crs)

#%%
traj_gdf_nf_a_2193.head(1000).explore() # duplicate location!!!!!
#%%
print(traj_gdf_nf_a_2193.head(1000).lng.nunique()) # 3
print(traj_gdf_nf_a_2193.head(1000).lat.nunique()) # 1
print(traj_gdf_nf_a_2193.head(1000).uid.nunique()) # 1
print(traj_gdf_nf_a_2193.head(1000).uid.unique()) # '05001957978e7d64c4c542c191feb5e9d5365a13'
print(traj_gdf_nf_a_2193.head(1000).tid.nunique()) # 7 --> different dates, but still same lat and mostly same lng
print(traj_gdf_nf_a_2193.head(1000).unix_timestamp.nunique()) # 1000 points, 999 different time stamps


#%% how many points (by user) have the same lat or lng
print(traj_gdf_nf_a_2193.head(4500).lat.nunique()) # 1 - at least the first 4500 points have the same latitutde
print(traj_gdf_nf_a_2193.head(4500).lng.nunique()) # 3
print(traj_gdf_nf_a_2193.head(5000).uid.nunique()) # 1

#%% what is the time difference between these points?
traj_gdf_nf_a_2193.head(500).unix_timestamp
#%% sort by  value - uid, then timestamp
traj_gdf_nf_a_2193_s = traj_gdf_nf_a_2193.sort_values(by=['uid', 'unix_timestamp'])

#%% seconds to previous point
#traj_gdf_nf_a_2193_s['s_to_previous_point'] = traj_gdf_nf_a_2193_s['unix_timestamp'].diff()
# first difference for each user should be NaN/ not calculated based on other users
traj_gdf_nf_a_2193_s['s_to_previous_point'] = traj_gdf_nf_a_2193_s.groupby('uid')['unix_timestamp'].transform(lambda x: x - x.shift(1))
traj_gdf_nf_a_2193_s.head()
#%% look at user that is off, later look for other users with same isse
u = traj_gdf_nf_a_2193_s[traj_gdf_nf_a_2193_s.uid =='05001957978e7d64c4c542c191feb5e9d5365a13']
u
#%%
print(u.lat.nunique())
print(u.lng.nunique())
#%% find duplicates in either lat or lng
# mark duplicates as True
u_lat_d = u['lat'].duplicated(keep=False)
u_lng_d = u['lng'].duplicated(keep=False)

# Combine the duplicates
u_latlng_d = u_lat_d | u_lng_d

# Filter DataFrame to show only rows with duplicates in either column
u_d_latlng_df = u[u_latlng_d]

u_d_latlng_df
#%%
print(len(u_d_latlng_df)) # 336786
print(u_d_latlng_df.lat.nunique()) # 8447
print(u_d_latlng_df.lng.nunique()) # 6122

#%%
print(u_d_latlng_df.crs)
u_d_latlng_df.to_file('D:/DataProcessing/noisefiltering_2/u_d_latlng_df.geojson', driver='GeoJSON')



#%% look at points where lat, lng AND unix timestamp are the same = complete duplicates
p_d = traj_gdf_nf_a_2193_s[traj_gdf_nf_a_2193_s.duplicated(subset=['uid', 'lat', 'lng', 'unix_timestamp'], keep=False)] 
print(len(p_d))
print(p_d.point_id.nunique())
print(p_d.uid.nunique())
#%% easy fix: drop duplicates
%%time
traj_gdf_nf_a_2193_s_nllunixd = traj_gdf_nf_a_2193_s.drop_duplicates(subset =['uid', 'lat', 'lng', 'unix_timestamp'], keep='first')
print(p_d.point_id.nunique() == len(traj_gdf_nf_a_2193_s) - len(traj_gdf_nf_a_2193_s_nllunixd))
print(len(traj_gdf_nf_a_2193_s) - len(traj_gdf_nf_a_2193_s_nllunixd)) # expected 7 = print(p_d.point_id.nunique())



#%% look at points where lat and lng are the same
p_latlng_d = traj_gdf_nf_a_2193_s_nllunixd[traj_gdf_nf_a_2193_s_nllunixd.duplicated(subset=['uid', 'lat', 'lng'], keep=False)] 
print(len(p_latlng_d))
print(traj_gdf_nf_a_2193_s.uid.nunique())
print(p_latlng_d.uid.nunique()) # every user has at least one duplicate lat lng point
print(p_latlng_d.lat.nunique())
print(p_latlng_d.lng.nunique())
print(p_latlng_d.unix_timestamp.nunique())

p_latlng_d.head()
#%%
grouped = p_latlng_d.groupby(['uid', 'lat', 'lng'])

# Iterate over each group
for (name, group) in grouped:
    print(f"Group: {name}")
    print(group)
    print(len(group))
    #group.explore() # only time is a difference
    print()
#%% same as, where count = lenght of gruop = number of points that have the same uid, lat, lng
# no info on timedifference between points
count_p_latlng_d = p_latlng_d.groupby(['uid', 'lat', 'lng'])['nzl'].count().reset_index()
print(count_p_latlng_d.nzl.median()) # 2 points
print(count_p_latlng_d.nzl.min()) # 2 points
print(count_p_latlng_d.nzl.max()) # max 2,542 points with same uid, lat, lng
#%%
count_p_latlng_d_minsec = p_latlng_d.groupby(['uid', 'lat', 'lng'])['s_to_previous_point'].min().reset_index()
count_p_latlng_d_minsec
#%%
count_p_latlng_d_mediansec = p_latlng_d.groupby(['uid', 'lat', 'lng'])['s_to_previous_point'].median().reset_index()
count_p_latlng_d_mediansec
#%%
count_p_latlng_d_maxsec = p_latlng_d.groupby(['uid', 'lat', 'lng'])['s_to_previous_point'].max().reset_index()
count_p_latlng_d_maxsec

#%% look at extreme number of duplicates
count_p_latlng_d_sv = count_p_latlng_d.sort_values(by='nzl', ascending=False)
count_p_latlng_d_sv.head(20)

#%% histogram of occurence of same uid, lat, lng
import seaborn as sns
import matplotlib.pyplot as plt
sns.histplot(count_p_latlng_d['nzl'], bins=10)
#%%
sns.histplot(count_p_latlng_d['nzl'], binwidth=50)

plt.xlim(0, 3000) 
plt.ylim(0, 2000) 

plt.xlabel('trajectory points with the same uid, lat, and lng')
plt.ylabel('count (capped at 2000)')

plt.show()


#%%
print(traj_gdf_nf_a_2193_s.uid.nunique() == p_latlng_d.uid.nunique())
u_d_c = p_latlng_d.groupby('uid')['nzl'].count().reset_index()
print(u_d_c.nzl.median()) # the median duplicate exact lat/lng match per user is 35,972 points
print(u_d_c.nzl.min()) # every user has at least 2330 duplicate lat/lng pairs - unix timestamp may/ will vary
print(u_d_c.nzl.max())


# %% look at the timestamps


# %%

#%% look at speed between points