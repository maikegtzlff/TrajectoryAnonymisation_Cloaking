#%%
# Total time spent at most important cluster (home and work)
# max per 24 hours divided by 24 and 7 tp get average per day

# average time spent at most important cluster per day

#%%
#%%
import pandas as pd
import numpy as np
# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')

# load data
stop_segments_clustered_workhome_df = pd.read_csv('Output_291123/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_stops_clustered_workhome_ranked.csv')

# add datetime
stop_segments_clustered_workhome_df['datetime_akl_tz_dt'] = pd.to_datetime(stop_segments_clustered_workhome_df['datetime_akl_tz']) 
print('currently no timezone assigned? ', stop_segments_clustered_workhome_df['datetime_akl_tz_dt'].dt.tz)
stop_segments_clustered_workhome_df['datetime_akl_tz_dt'] = stop_segments_clustered_workhome_df['datetime_akl_tz_dt'].dt.tz_convert('Pacific/Auckland')
print('currently no timezone assigned? ', stop_segments_clustered_workhome_df['datetime_akl_tz_dt'].dt.tz)
print(stop_segments_clustered_workhome_df.dtypes)

stop_segments_clustered_workhome_df.head()

#%%
# time spent at location - linked to stop id, aggregated to cluster in c_sum_stop_duration_s
# only count once per cluster, only keep first occurence of cluster
sigloc_t = stop_segments_clustered_workhome_df.drop_duplicates(subset=['cluster_id'])

# only interested in home or work locations
hw_t=sigloc_t.loc[(sigloc_t['proxy_home_work_final'] == 'home') | (sigloc_t['proxy_home_work_final'] == 'work' )].copy()
print( 'number of users without a home or work cluster: ', stop_segments_clustered_workhome_df.uid.nunique() - hw_t.uid.nunique())
hw_t['c_sum_stop_duration_s_dailyavg'] = hw_t['c_sum_stop_duration_s']/7
print('median average number of hours spent at home or work cluster daily:', hw_t['c_sum_stop_duration_s_dailyavg'].median()/60/60)
# median daily time spent at cluster in hours
print(hw_t.groupby('proxy_home_work_final')['c_sum_stop_duration_s_dailyavg'].median()/60/60)
hw_t.groupby('proxy_home_work_final')['c_sum_stop_duration_s_dailyavg'].count()

#%%
stopid = stop_segments_clustered_workhome_df.drop_duplicates(subset=['stop_id'])
# only interested in home or work locations
hw_stopid=stopid.loc[(stopid['proxy_home_work_final'] == 'home') | (stopid['proxy_home_work_final'] == 'work' )].copy()

# all clusters (either home or work)
clusterid_t_d = hw_stopid.groupby(['cluster_id', 'day'])['stop_duration_s'].sum().to_frame().reset_index()     
clusterid_t_d_m = clusterid_t_d.groupby(['cluster_id'])['stop_duration_s'].median().to_frame().reset_index()         
print(clusterid_t_d_m.stop_duration_s.median()/60/60) # median of median dailt time spent at cluster                     

# split by home and work
clusterid_t_d_hw = hw_stopid.groupby(['cluster_id', 'proxy_home_work_final', 'day'])['stop_duration_s'].sum().to_frame().reset_index()     
clusterid_t_d_m_hw = clusterid_t_d_hw.groupby(['cluster_id', 'proxy_home_work_final'])['stop_duration_s'].median().to_frame().reset_index()         
clusterid_t_d_m_h = clusterid_t_d_m_hw.loc[(clusterid_t_d_m_hw['proxy_home_work_final'] == 'home')].copy()
clusterid_t_d_m_w = clusterid_t_d_m_hw.loc[(clusterid_t_d_m_hw['proxy_home_work_final'] == 'work')].copy()

print(clusterid_t_d_m_w.stop_duration_s.median()/60/60)# median of median daily time spent at cluster    
print(clusterid_t_d_m_h.stop_duration_s.median()/60/60) # median of median daily time spent at cluster    
