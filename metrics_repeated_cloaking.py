#%% open all files in folder
# E:/data/output/top100users_alltime_maike_test_all/cloaking/metrics/byUser/
folder_path = "E:/data/output/top100users_alltime_maike_test_all/cloaking/metrics/byUser/"

# Get all parquet file paths in the folder
parquet_files = [os.path.join(folder_path, f) for f in os.listdir(folder_path) if f.endswith('.parquet')]

# Read each parquet file into a GeoDataFrame and store it in a list
clkd_traj_desc_m_tid_r30 = [pd.read_parquet(file) for file in parquet_files]
#%%
for r in range(len(clkd_traj_desc_m_tid_r30)):
    print(r)
    clkd_traj_desc_m_tid_r30[r]['repeated_cloaking'] = r
#%%
clkd_traj_desc_m_tid_r30[0].head()
#%%
clkd_traj_desc_m_tid_r30_df = pd.concat(clkd_traj_desc_m_tid_r30)
clkd_traj_desc_m_tid_r30_df.head()
#%% get median information loss by user after cloaking 30 times
u_il_median = clkd_traj_desc_m_tid_r30_df.groupby('uid')['uid_n_point_id_chng_per'].median().reset_index()
u_il_median[u_il_median['uid'].isin(['233fcca62bd9fd22213e17f78eaee17c55b742f0', '800816e9960edd7e4bd41344a2f75141d99068f5'])]
#%% scatter plot: median information loss vs total distance
u_il_median.head() # add total distance travelled
# get distance travelled
u_dist_travelled = traj_gdf_nf_active_desc_stps_senpts_rmvd.drop_duplicates(subset=['uid'])
u_dist_travelled = u_dist_travelled[['uid', 'u_dist_km_raw']].copy()
u_il_median_dist = u_il_median.merge(u_dist_travelled, on = 'uid', how='left' )
u_il_median_dist.head()
#%%
#u_il_median_dist['uid_n_point_id_chng_per'] = u_il_median_dist['uid_n_point_id_chng_per']*-1

sns.scatterplot(data=u_il_median_dist, x='u_dist_km_raw', y='uid_n_point_id_chng_per',  s=100, palette='Set1', legend=False)
    
# Add title and labels
plt.title('cloaking two significant locations at 100 to 150m, repeated 30 times')
plt.xlabel('totdal distance (km) recorded by user')
plt.ylabel('median information loss (%) by uid')
#%%
print(u_il_median_dist.uid_n_point_id_chng_per.median())
print(u_il_median_dist.uid_n_point_id_chng_per.min())
print(u_il_median_dist.uid_n_point_id_chng_per.max())
print(u_il_median_dist.uid_n_point_id_chng_per.std())

#%% bxoplots
#clkd_traj_desc_m_tid_r30_df['uid_n_point_id_chng_per'] = clkd_traj_desc_m_tid_r30_df['uid_n_point_id_chng_per'] *-1
sns.boxplot(x='uid', y='uid_n_point_id_chng_per', data=clkd_traj_desc_m_tid_r30_df, showfliers=False)
plt.xticks(rotation=90, fontsize=5)
plt.title('cloaking two significant locations at 100 to 150m, repeated 30 times')
plt.xlabel(' user')
plt.ylabel('information loss (%)')