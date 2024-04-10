
#%%
import pandas as pd
import numpy as np
# set wd
#os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.chdir('/Users/maikegatzlaff/Library/CloudStorage/OneDrive-TheUniversityofAuckland/DataProcessing/MovementAnonymisation/Cloaking_top100_alltime/')

from datetime import date, datetime, timedelta
todaydate=date.today()
today = todaydate.strftime("%b-%d-%Y")

#%%# load data
stop_segments_clustered_workhome_nn_df = pd.read_csv('Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k_workhome_nn_Apr-08-2024.csv')


#%% add datetime from unix timestamp
stop_segments_clustered_workhome_nn_df['datetime_gmt'] = pd.to_datetime(stop_segments_clustered_workhome_nn_df['unix_timestamp'], unit='s') 
print('currently no timezone assigned: ', stop_segments_clustered_workhome_nn_df['datetime_gmt'].dt.tz is None, 'expect True')
stop_segments_clustered_workhome_nn_df['datetime_gmt_tz'] = stop_segments_clustered_workhome_nn_df['datetime_gmt'].dt.tz_localize('UTC')
stop_segments_clustered_workhome_nn_df['datetime_akl_tz'] = stop_segments_clustered_workhome_nn_df['datetime_gmt_tz'].dt.tz_convert('Pacific/Auckland') # works, start and end time in local time
print('currently no timezone assigned? ', stop_segments_clustered_workhome_nn_df['datetime_akl_tz'].dt.tz is None, 'expect False')
print(stop_segments_clustered_workhome_nn_df.dtypes)

stop_segments_clustered_workhome_nn_df.head()
#%%
print(len(stop_segments_clustered_workhome_nn_df))
print(stop_segments_clustered_workhome_nn_df.uid.nunique())
print(stop_segments_clustered_workhome_nn_df.tid.nunique())


#%% ranking rules
# we are looking at locations as stop, i.e., not the number of stay segments building a cluster, but the unique stop_segment_ids in a cluster
# as we are interested in the frequency of visits to a location
# one point represents a stop
print(len(stop_segments_clustered_workhome_nn_df) == stop_segments_clustered_workhome_nn_df.stop_id.nunique(), 'expected True')

# ranking: total time spent at cluster*0.5 + frequency of stops to cluster*0.5

# get total time spent at cluster - cluster id is user based
#%%double check that there is only one unique stop_id per cluster - otherwise stop duration calculation is off
print(stop_segments_clustered_workhome_nn_df.stop_id.nunique() == len(stop_segments_clustered_workhome_nn_df), 'expected True')
u_duration_clusters = stop_segments_clustered_workhome_nn_df.groupby(['uid'])['stop_duration_sec'].sum().to_frame().reset_index() 
u_duration_clusters.rename(columns={'stop_duration_sec': 'sum_time_uid_sec'}, inplace=True)
u_duration_clusters



###############



#%% get ratio of time spent at cluster
totaltime_cluster = stop_segments_clustered_workhome_nn_df.groupby(['uid', 'cluster_id'])['stop_duration_sec'].sum().to_frame().reset_index() 
totaltime_cluster.rename(columns={'stop_duration_sec': 'sum_time_cluster_sec'}, inplace=True)
totaltime_cluster
# join total duration by user to duration at cluster
TimeSpentAtLoc = totaltime_cluster.merge(u_duration_clusters, on= 'uid')
TimeSpentAtLoc['ratio_duration_cluster'] = TimeSpentAtLoc['sum_time_cluster_sec']/TimeSpentAtLoc['sum_time_uid_sec']
TimeSpentAtLoc
# weighted average TimeSpentAtLoc['ratio_duration_cluster']



#%% get frequency of visits ratio
totalvisits_u = stop_segments_clustered_workhome_nn_df.groupby(['uid'])['stop_duration_sec'].count().to_frame().reset_index() 
totalvisits_u.rename(columns={'stop_duration_sec': 'n_visits_total_u'}, inplace=True)
totalvisits_u

# to cluster
totalvisits_cluster = stop_segments_clustered_workhome_nn_df.groupby(['uid', 'cluster_id'])['stop_duration_sec'].count().to_frame().reset_index() 
totalvisits_cluster.rename(columns={'stop_duration_sec': 'n_visits_total_cluster'}, inplace=True)
totalvisits_cluster

# get ratio of frequencies
FreqVisitToLoc = totalvisits_cluster.merge(totalvisits_u, on= 'uid')
FreqVisitToLoc['ratio_freq_cluster'] = FreqVisitToLoc['n_visits_total_cluster']/FreqVisitToLoc['n_visits_total_u']
FreqVisitToLoc
#%% add visitation frequency to 
clusters_ratio = TimeSpentAtLoc.merge(FreqVisitToLoc, on=['uid', 'cluster_id'])
clusters_ratio


#%% rank based on weighted average of ratios
# calculate weighted averag
clusters_ratio['w_average'] = (clusters_ratio['ratio_duration_cluster']*0.5 + clusters_ratio['ratio_freq_cluster']*0.5)
print(clusters_ratio['w_average'].min())
print(clusters_ratio['w_average'].max())

# rank by uid
clusters_ratio['rank'] = clusters_ratio.groupby(['uid'])['w_average'].rank('dense', ascending=False)
clusters_ratio

#%% compare to ranking based on weekly time/weekly visits
############################
#%% compare to ranking based on weekly time/weekly visits
# get median frequency to clusters
totalvisits_weekly_u = stop_segments_clustered_workhome_nn_df.groupby(['uid', 'Year_WeekNr'])['stop_duration_sec'].count().to_frame().reset_index() 
totalvisits_weekly_u.rename(columns={'stop_duration_sec': 'n_visits_total_weekly_u'}, inplace=True)
totalvisits_weekly_u

# get median weekly value per user
totalvisits_weekly_u_median = totalvisits_weekly_u.groupby(['uid'])['n_visits_total_weekly_u'].median().to_frame().reset_index()
totalvisits_weekly_u_median.rename(columns={'n_visits_total_weekly_u':'median_n_visits_total_weekly_u'}, inplace=True)
totalvisits_weekly_u_median

#%% to cluster
totalvisits_cluster_weekly = stop_segments_clustered_workhome_nn_df.groupby(['uid', 'cluster_id', 'Year_WeekNr'])['stop_duration_sec'].count().to_frame().reset_index() 
totalvisits_cluster_weekly.rename(columns={'stop_duration_sec': 'n_visits_total_weekly_cluster'}, inplace=True)
totalvisits_cluster_weekly

# get median weekly visits to cluster
totalvisits_cluster_weekly_median = totalvisits_cluster_weekly.groupby(['uid', 'cluster_id'])['n_visits_total_weekly_cluster'].median().to_frame().reset_index()
totalvisits_cluster_weekly_median.rename(columns={'n_visits_total_weekly_cluster':'median_n_visits_total_weekly_cluster'}, inplace=True)
totalvisits_cluster_weekly_median
#%%
# get ratio of frequencies
FreqVisitToLoc_weekly = totalvisits_cluster_weekly_median.merge(totalvisits_weekly_u_median, on= 'uid')
FreqVisitToLoc_weekly['ratio_freq_cluster_weekly'] = FreqVisitToLoc_weekly['median_n_visits_total_weekly_cluster']/FreqVisitToLoc_weekly['median_n_visits_total_weekly_u']
print(FreqVisitToLoc_weekly['ratio_freq_cluster_weekly'].min())
print(FreqVisitToLoc_weekly['ratio_freq_cluster_weekly'].max()) # over 1
print(FreqVisitToLoc_weekly['ratio_freq_cluster_weekly'].median())

FreqVisitToLoc_weekly

#%% look at cluster with ratio of over 1
FreqVisitToLoc_weekly.loc[FreqVisitToLoc_weekly['ratio_freq_cluster_weekly']>1]



#%% get median weekly time spent at clusters
# total time spent at all clusters during a week by a user
totaltime_cluster_weekly_u = stop_segments_clustered_workhome_nn_df.groupby(['uid', 'Year_WeekNr'])['stop_duration_sec'].sum().to_frame().reset_index() 
totaltime_cluster_weekly_u.rename(columns={'stop_duration_sec': 'sum_time_cluster_sec_weekly_u'}, inplace=True)
totaltime_cluster_weekly_u
# get median weekly value per user
totaltime_cluster_weekly_u_median = totaltime_cluster_weekly_u.groupby(['uid'])['sum_time_cluster_sec_weekly_u'].median().to_frame().reset_index()
totaltime_cluster_weekly_u_median.rename(columns={'sum_time_cluster_sec_weekly_u':'median_sum_time_cluster_sec_weekly_u'}, inplace=True)
totaltime_cluster_weekly_u_median


# total time spent at cluster during a week
totaltime_cluster_weekly = stop_segments_clustered_workhome_nn_df.groupby(['uid', 'cluster_id', 'Year_WeekNr'])['stop_duration_sec'].sum().to_frame().reset_index() 
totaltime_cluster_weekly.rename(columns={'stop_duration_sec': 'sum_time_cluster_sec_weekly'}, inplace=True)
totaltime_cluster_weekly

# get median weekly value per user and cluster
totaltime_cluster_weekly_median = totaltime_cluster_weekly.groupby(['uid', 'cluster_id'])['sum_time_cluster_sec_weekly'].median().to_frame().reset_index()
totaltime_cluster_weekly_median.rename(columns={'sum_time_cluster_sec_weekly':'median_sum_time_cluster_sec_weekly'}, inplace=True)
totaltime_cluster_weekly_median

# get median weekly visits
totaltime_cluster_weekly_median_ratio = totaltime_cluster_weekly_median.merge(totaltime_cluster_weekly_u_median, on='uid')

# get ratio
totaltime_cluster_weekly_median_ratio['ratio_weekly_time_cluster'] = totaltime_cluster_weekly_median_ratio['median_sum_time_cluster_sec_weekly']/ totaltime_cluster_weekly_median_ratio['median_sum_time_cluster_sec_weekly_u']
print(totaltime_cluster_weekly_median_ratio['ratio_weekly_time_cluster'].min())
print(totaltime_cluster_weekly_median_ratio['ratio_weekly_time_cluster'].max())
print(totaltime_cluster_weekly_median_ratio['ratio_weekly_time_cluster'].median())

# max ratio is over 1
totaltime_cluster_weekly_median_ratio

#%%
totaltime_cluster_weekly_median_ratio.loc[totaltime_cluster_weekly_median_ratio['ratio_weekly_time_cluster']>1]
# one cluster has a ration over 1
# because we are working with median values?
# 2f045c7257c6dde74701e7cca8cbb6aba710c39b_68 same cluster as with frequency

#%% join duration and frequency ratios
clusters_ratio_weekly = FreqVisitToLoc_weekly.merge(totaltime_cluster_weekly_median_ratio, on =['uid', 'cluster_id'])
clusters_ratio_weekly

# calculate weighted averag
clusters_ratio_weekly['w_average_weekly'] = (clusters_ratio_weekly['ratio_weekly_time_cluster']*0.5 + clusters_ratio_weekly['ratio_freq_cluster_weekly']*0.5)
print(clusters_ratio_weekly['w_average_weekly'].min())
print(clusters_ratio_weekly['w_average_weekly'].max()) # over 1
print('cluster with weighted average above 1',(clusters_ratio_weekly.loc[clusters_ratio_weekly['w_average_weekly']>1])['cluster_id'].unique())
print('user with weighted average above 1',(clusters_ratio_weekly.loc[clusters_ratio_weekly['w_average_weekly']>1])['uid'].unique())

# rank by uid
clusters_ratio_weekly['rank'] = clusters_ratio_weekly.groupby(['uid'])['w_average_weekly'].rank('dense', ascending=False)
clusters_ratio_weekly

#%% look at user with  weighted average values over 1
clusters_ratio_weekly.loc[clusters_ratio_weekly['uid'] == '2f045c7257c6dde74701e7cca8cbb6aba710c39b'].sort_values('w_average_weekly', ascending=False)





###############
#%% compare ranks based on weekly median to ranks based on total weighted averages
# reduce df
clusters_ratio_r = clusters_ratio[['uid', 'cluster_id', 'rank']].copy()
clusters_ratio_r.rename(columns={'rank': 'rank_total'}, inplace=True)

clusters_ratio_weekly_r = clusters_ratio_weekly[['uid', 'cluster_id', 'rank']].copy()
clusters_ratio_weekly_r.rename(columns={'rank': 'rank_weekly_median'}, inplace=True)

# merge df
ranks = clusters_ratio_r.merge(clusters_ratio_weekly_r, on = ['uid', 'cluster_id']) # different ranking results - 6 vs 28, 92 vs 58
ranks

#%%
fig, ax = plt.subplots()
sns.regplot(ax=ax,
    data=ranks, x="rank_total", y="rank_weekly_median",
    ci=99, marker="x", color=".3", line_kws=dict(color="r")
)
ax.set_xlim(0,11)
ax.set_ylim(0,11)

###############




#%% minimum of two hours a week?

# Following Ahas’s et al. (2010a; b) definition of significant aka anchor locations, an individual has to spend in such location minimum two hours within a week
# get weekly time spent at cluster
clusters_weekly_time = stop_segments_clustered_workhome_nn_df.groupby(['cluster_id','Year_WeekNr'])['stop_duration_sec'].sum().to_frame().reset_index() 
# median time spent at cluster during a week (in seconds)
clusters_weekly_time_median = clusters_weekly_time.groupby(['cluster_id'])['stop_duration_sec'].median().to_frame().reset_index()
clusters_weekly_time_median.rename(columns={'stop_duration_sec':'stop_duration_sec_weekly_median'}, inplace=True)
# at least two hours?
clusters_weekly_time_median['Aha2010_min2hw'] = clusters_weekly_time_median['stop_duration_sec_weekly_median'] >= 7200
clusters_weekly_time_median

#%% merge to ranked clusters
clusters_ranked_sigaha = clusters_ranked.merge(clusters_weekly_time_median, on='cluster_id')

# look at 5 most significant locations
top5 = clusters_ranked_sigaha.loc[clusters_ranked_sigaha['sig_top5'] == True]
print(top5['cluster_id'].nunique())
print(len(top5))
aha = top5.groupby(['Aha2010_min2hw'])['cluster_id'].count().to_frame().reset_index() 
aha
# out of 88 significant locations up to rank 5, 25 do not have an average weekly stay of 2 hours
aha['Aha2010_min2hw'][0] # False
aha['cluster_id'][0] # 25
aha['Aha2010_min2hw'][1] # True
aha['cluster_id'][1] # 63

# 88 = 100% = len(top5)
# 1 = 100/88 = (100/len(top5))
# 25 = (100/88) * 25 = (100/len(top5)) * aha['cluster_id'][0]

print(round((100/len(top5)) * aha['cluster_id'][0],0), 'percent of the most five significant locations have median weekly stays of under 2 hours ')

#%% look at sig 4 and 2
# look at 5 most significant locations

top2 = clusters_ranked_sigaha.loc[clusters_ranked_sigaha['sig_rank'] <= 2]
print(top2['cluster_id'].nunique())
print(len(top2))
aha = top2.groupby(['Aha2010_min2hw'])['cluster_id'].count().to_frame().reset_index() 
aha
# out of 88 significant locations up to rank 5, 25 do not have an average weekly stay of 2 hours
aha['Aha2010_min2hw'][0] # False
aha['cluster_id'][0] # 25
aha['Aha2010_min2hw'][1] # True
aha['cluster_id'][1] # 63


print(round((100/len(top2)) * aha['cluster_id'][0],0), 'percent of the most five significant locations have median weekly stays of under 2 hours ')





#%% The time spent in the four initial SPs (home and SPs 1, 2, and 3) accounts on average for 90% of people’s total time spent in places where people stop.” (Sila-Nowicka et al., 2023)
# get total time spent at all clusters
u_time_clusters = clusters_ranked_sigaha.groupby(['uid'])['sum_time_cluster_s'].sum().to_frame().reset_index()
#%% get time spent at the top 5 sigificant locations
top5 = clusters_ranked_sigaha.loc[clusters_ranked_sigaha['sig_top5'] == True]

top5_u_time_clusters = top5.groupby(['uid'])['sum_time_cluster_s'].sum().to_frame().reset_index()
top5_u_time_clusters.rename(columns={'sum_time_cluster_s':'t5_sum_time_cluster_s'}, inplace=True)
top5_u_time_clusters
#%% get time spent at the top 4 sigificant locations
top4 = clusters_ranked_sigaha.loc[clusters_ranked_sigaha['sig_rank'] <= 4]
top4_u_time_clusters = top4.groupby(['uid'])['sum_time_cluster_s'].sum().to_frame().reset_index()
top4_u_time_clusters.rename(columns={'sum_time_cluster_s':'t4_sum_time_cluster_s'}, inplace=True)
top4_u_time_clusters

#%% get time spent at the top 2 sigificant locations
top2 = clusters_ranked_sigaha.loc[clusters_ranked_sigaha['sig_rank'] <= 2]
top2_u_time_clusters = top2.groupby(['uid'])['sum_time_cluster_s'].sum().to_frame().reset_index()
top2_u_time_clusters.rename(columns={'sum_time_cluster_s':'t2_sum_time_cluster_s'}, inplace=True)
top2_u_time_clusters

#%% merge
u_time_clusters_t5 = u_time_clusters.merge(top5_u_time_clusters, on = 'uid')
u_time_clusters_t5['per_time_t5'] = round((100/u_time_clusters_t5['sum_time_cluster_s']) * u_time_clusters_t5['t5_sum_time_cluster_s'],2)
print(round(u_time_clusters_t5['per_time_t5'].median(),2), 'percent of time spent at stops is spent at the five most sensitive locations')

u_time_clusters_t5_t4 = u_time_clusters_t5.merge(top4_u_time_clusters, on = 'uid')
u_time_clusters_t5_t4['per_time_t4'] = round((100/u_time_clusters_t5_t4['sum_time_cluster_s']) * u_time_clusters_t5_t4['t4_sum_time_cluster_s'],2)
print(round(u_time_clusters_t5_t4['per_time_t4'].median(),2), 'percent of time spent at stops is spent at the four most sensitive locations')

u_time_clusters_t5_t4_t2 = u_time_clusters_t5_t4.merge(top2_u_time_clusters, on = 'uid')
u_time_clusters_t5_t4_t2['per_time_t2'] = round((100/u_time_clusters_t5_t4_t2['sum_time_cluster_s']) * u_time_clusters_t5_t4_t2['t2_sum_time_cluster_s'],2)
print(round(u_time_clusters_t5_t4_t2['per_time_t2'].median(),2), 'percent of time spent at stops is spent at the two most sensitive locations')

#%%
#%% get time spent at the top 2 sigificant locations
top10 = clusters_ranked_sigaha.loc[clusters_ranked_sigaha['sig_rank'] <= 10]
top10_u_time_clusters = top10.groupby(['uid'])['sum_time_cluster_s'].sum().to_frame().reset_index()
top10_u_time_clusters.rename(columns={'sum_time_cluster_s':'t10_sum_time_cluster_s'}, inplace=True)
top10_u_time_clusters
#%% merge 
u_time_clusters_t5_t4_t2_t10 = u_time_clusters_t5_t4_t2.merge(top10_u_time_clusters, on = 'uid')
u_time_clusters_t5_t4_t2_t10['per_time_t2'] = round((100/u_time_clusters_t5_t4_t2_t10['sum_time_cluster_s']) * u_time_clusters_t5_t4_t2_t10['t10_sum_time_cluster_s'],2)
print(round(u_time_clusters_t5_t4_t2_t10['per_time_t2'].median(),2), 'percent of time spent at stops is spent at the 10 most sensitive locations')


#%% get time spent at ranked clusters on weekdays vs weekends
# sum of all stops within cluster == on all weekdays/ all weekends != on any weekday
totaltime_cluster_days = stop_segments_clustered_workhome_nn_df.groupby(['cluster_id', 'date','WeekendWeekday'])['stop_duration_sec'].sum().to_frame().reset_index() 
totaltime_cluster_days.rename(columns={'stop_duration_sec': 'sum_time_cluster_s'}, inplace=True)
totaltime_cluster_days

# median by weekday/weekend
mediantime_cluster_days = totaltime_cluster_days.groupby(['cluster_id','WeekendWeekday'])['sum_time_cluster_s'].median().to_frame().reset_index() 
mediantime_cluster_days.rename(columns={'sum_time_cluster_s': 'median_daily_time_cluster_s'}, inplace=True)
mediantime_cluster_days

# add ranking 
clusters_ranked_sigaha_r = clusters_ranked_sigaha[['cluster_id', 'sig_rank', 'Aha2010_min2hw']].copy()
clusters_ranked_sigaha_r
# add  home/work info
#clusters_ranked # 4755 rows
workhomeproxy = stop_segments_clustered_workhome_nn_df.drop_duplicates(subset='cluster_id')
workhomeproxy_cluster = workhomeproxy[['cluster_id', 'proxy']].copy()
workhomeproxy_cluster

clusters_ranked_sigaha_workhome = clusters_ranked_sigaha_r.merge(workhomeproxy_cluster, on='cluster_id')
clusters_ranked_sigaha_workhome

# get average time spent at cluster based on ranking
mediantime_cluster_days_ranked = mediantime_cluster_days.merge(clusters_ranked_sigaha_workhome, on='cluster_id')
print(len(mediantime_cluster_days) == len(mediantime_cluster_days_ranked), 'expected True')
mediantime_cluster_days_ranked

mediantime_cluster_days_ranked_median = mediantime_cluster_days_ranked.groupby(['sig_rank', 'WeekendWeekday'])['median_daily_time_cluster_s'].median().to_frame().reset_index()
mediantime_cluster_days_ranked_median['median_daily_time_cluster_min'] = mediantime_cluster_days_ranked_median['median_daily_time_cluster_s']/60
mediantime_cluster_days_ranked_median.head(40)

#%%
mediantime_cluster_days_ranked_median.to_csv(f'Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k_workhome_nn_ranked_median_daily_duratino_weekendweekday{today}.csv', index=False)  



#%% merge home work proxy info
clusters_ranked_proxies = clusters_ranked.merge(workhomeproxy_cluster, on='cluster_id')
print(len(clusters_ranked_proxies)==len(clusters_ranked), 'expected True')
clusters_ranked_proxies

#%% save to csv
clusters_ranked_proxies.to_csv(f'Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k_workhome_nn_ranked_{today}.csv', index=False)  







#%% add ranking info to all clustered points (i.e., stop segments)
# load clustered stops
#stop_segments_clustered = pd.read_csv('Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k.csv')
stop_segments_clustered = pd.read_csv('Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k_Mar-28-2024.csv')
stop_segments_clustered.head()
#%%
print(len(stop_segments_clustered))
stop_segments_clustered_ranked = stop_segments_clustered.merge(clusters_ranked_proxies, on=['cluster_id', 'uid'], how='left')
print(len(stop_segments_clustered_ranked))
print(len(stop_segments_clustered) == len(stop_segments_clustered_ranked), 'expected True')
print(stop_segments_clustered_ranked.sig_rank.unique()) # nan for noisy clusters
stop_segments_clustered_ranked


#%% save to csv
stop_segments_clustered_ranked.to_csv(f'Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k_workhome_nn_stops_ranked_{today}.csv', index=False)  
#%%
print(f'Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k_workhome_nn_stops_ranked_{today}.csv')






#%% add trajectory points that are not stop - based on point_id
# load preprocessed trajectory points
ftdf_df = pd.read_csv('Output_Cloaking_top100_alltime/A_1_8_03_top100_alltime_activeusers_ftdf_150kmh_noisefiltered.csv')
print(len(ftdf_df))
#%% check users
print(ftdf_df.uid.nunique())
#%%
# only keep users for whom stops have been detected and ranked
ftdf_df_u = ftdf_df[ftdf_df['uid'].isin(stop_segments_clustered_ranked.uid.unique())]
print(ftdf_df_u.uid.nunique())
print(ftdf_df_u.uid.nunique() == stop_segments_clustered_ranked.uid.nunique())
print(len(ftdf_df_u))
#%% add ranking info to preprocessed data
ftdf_df_u_sigloc = ftdf_df_u.merge(stop_segments_clustered_ranked, how='left')
print(len(ftdf_df_u_sigloc) == len(ftdf_df_u), 'expected True')
print(ftdf_df_u_sigloc.uid.nunique()) # only have stops for 22
ftdf_df_u_sigloc



#%% save to csv
ftdf_df_u_sigloc.to_csv(f'Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_significantLocations_{today}.csv', index=False)  
print(f'Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_significantLocations_{today}.csv')
