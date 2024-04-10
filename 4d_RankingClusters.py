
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
import matplotlib.pyplot as plt
import seaborn as sns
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
clusters_ranked_sigaha = clusters_ratio.merge(clusters_weekly_time_median, on='cluster_id')

#%%
def get_avgweeklystay_aha(df, rank):
    top_r = df.loc[df['rank'] <= rank]
    aha = top_r.groupby(['Aha2010_min2hw'])['cluster_id'].count().to_frame().reset_index() 
    
    print(round((100/len(top_r)) * aha['cluster_id'][0],0), f'percent of the most {rank} significant locations have median weekly stays of under 2 hours ')
    return(aha)

#%%
for i in [10, 5,4,2, 1]:
    get_avgweeklystay_aha(clusters_ranked_sigaha, i)


#%% The time spent in the four initial SPs (home and SPs 1, 2, and 3) accounts on average for 90% of people’s total time spent in places where people stop.” (Sila-Nowicka et al., 2023)
def get_timeratio_sigloc(df, ranks):
    u_time_clusters = df.groupby(['uid'])['sum_time_cluster_sec'].sum().to_frame().reset_index()
    u_time_clusters.rename(columns={'sum_time_cluster_sec':'u_sum_time_cluster_sec'}, inplace=True)

    # get time spent at the top x sigificant locations
    l_time_cluster_r = []
    for i in ranks:
        top_r = clusters_ranked_sigaha.loc[clusters_ranked_sigaha['rank'] <= i]
        top_r_u_time_clusters = top_r.groupby(['uid'])['sum_time_cluster_sec'].sum().to_frame().reset_index()
        top_r_u_time_clusters.rename(columns={'sum_time_cluster_sec':'r_sum_time_cluster_sec'}, inplace=True)
        top_r_u_time_clusters['upto_sigloc_rank'] = i
        l_time_cluster_r.append(top_r_u_time_clusters)
    time_cluster_r = pd.concat(l_time_cluster_r)

    u_time_clusters_r = u_time_clusters.merge(time_cluster_r, on = 'uid')
    u_time_clusters_r['per_time'] = (100/u_time_clusters_r['u_sum_time_cluster_sec']) * u_time_clusters_r['r_sum_time_cluster_sec']
    
    u_time_clusters_r_pertime = u_time_clusters_r.groupby(['upto_sigloc_rank'])['per_time'].median().to_frame().reset_index()
    #print(round(u_time_clusters_t5['per_time_t5'].median(),2), 'percent of time spent at stops is spent at the five most sensitive locations')


    return(u_time_clusters_r_pertime)

#%% percent of time spent at stops is spent at the x most sensitive locations
get_timeratio_sigloc(clusters_ranked_sigaha, [10, 5,4,2])



#%% get time spent at ranked clusters on weekdays vs weekends
def get_siglocdurations_weekdays(df_clusters, df_clusterranking, maxrank):
    # sum of all stops within cluster == on all weekdays/ all weekends != on any weekday
    totaltime_cluster_days = df_clusters.groupby(['cluster_id', 'date','WeekendWeekday'])['stop_duration_sec'].sum().to_frame().reset_index() 
    totaltime_cluster_days.rename(columns={'stop_duration_sec': 'sum_time_cluster_sec'}, inplace=True)
    totaltime_cluster_days

    # median by weekday/weekend
    mediantime_cluster_days = totaltime_cluster_days.groupby(['cluster_id','WeekendWeekday'])['sum_time_cluster_sec'].median().to_frame().reset_index() 
    mediantime_cluster_days.rename(columns={'sum_time_cluster_sec': 'median_daily_time_cluster_s'}, inplace=True)
    mediantime_cluster_days

    # add ranking 
    clusters_ranked_sigaha_r = df_clusterranking[['cluster_id', 'rank', 'Aha2010_min2hw']].copy()
    clusters_ranked_sigaha_r
    # add  home/work info
    #clusters_ranked # 4755 rows
    workhomeproxy = df_clusters.drop_duplicates(subset='cluster_id')
    workhomeproxy_cluster = workhomeproxy[['cluster_id', 'proxy']].copy()
    workhomeproxy_cluster

    clusters_ranked_sigaha_workhome = clusters_ranked_sigaha_r.merge(workhomeproxy_cluster, on='cluster_id')
    clusters_ranked_sigaha_workhome

    # get average time spent at cluster based on ranking
    mediantime_cluster_days_ranked = mediantime_cluster_days.merge(clusters_ranked_sigaha_workhome, on='cluster_id')
    print(len(mediantime_cluster_days) == len(mediantime_cluster_days_ranked), 'expected True')
    mediantime_cluster_days_ranked

    mediantime_cluster_days_ranked_median = mediantime_cluster_days_ranked.groupby(['rank', 'WeekendWeekday'])['median_daily_time_cluster_s'].median().to_frame().reset_index()
    mediantime_cluster_days_ranked_median['median_daily_time_cluster_min'] = mediantime_cluster_days_ranked_median['median_daily_time_cluster_s']/60
    
    return(mediantime_cluster_days_ranked_median.head(maxrank*2))

#%%
trank = 20
mediantime_cluster_days_ranked = get_siglocdurations_weekdays(stop_segments_clustered_workhome_nn_df, clusters_ranked_sigaha, trank)
mediantime_cluster_days_ranked

#%%
weekdays = mediantime_cluster_days_ranked.loc[mediantime_cluster_days_ranked['WeekendWeekday'] == 'weekday']
weekdays[['rank', 'median_daily_time_cluster_min']]
#%%
weekends = mediantime_cluster_days_ranked.loc[mediantime_cluster_days_ranked['WeekendWeekday'] == 'weekend']
weekends[['rank', 'median_daily_time_cluster_min']]


#%%
mediantime_cluster_days_ranked.to_csv(f'Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k_workhome_nn_ranked_median_daily_duratino_weekendweekday{today}_{trank}.csv', index=False)  







#%% merge home work proxy info
clusters_ranked = clusters_ranked_sigaha[['cluster_id', 'rank']].copy()
clusters_ranked.rename(columns={'rank': 'cluster_rank'}, inplace=True)

clusters_ranked_proxies = stop_segments_clustered_workhome_nn_df.merge(clusters_ranked, on='cluster_id')
print(len(stop_segments_clustered_workhome_nn_df) == len(clusters_ranked_proxies), 'expected True')
clusters_ranked_proxies

#%% look at ranking of home clusters
rankinghome = clusters_ranked_proxies[clusters_ranked_proxies.proxy.isin(['WorkHome', 'home'])]
print(rankinghome.cluster_rank.unique()) # home/workhome ranked up to rank 9...
print(rankinghome.cluster_rank.median())

print(len(rankinghome.loc[rankinghome['cluster_rank']>1]), 'home proxies out of', len(rankinghome), 'are not ranked as sig loc 1')
(len(rankinghome.loc[rankinghome['cluster_rank']>1]) / len(rankinghome) ) * 100 # 2.72%


#%% save to csv
clusters_ranked_proxies.to_csv(f'Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k_workhome_nn_ranked_{today}.csv', index=False)  







#%% add ranking info to all clustered points (i.e., stop segments)
# load clustered stops
#stop_segments_clustered = pd.read_csv('Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k.csv')
stop_segments_clustered = pd.read_csv('Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k_Mar-28-2024.csv')
# check for noisy clusters! noisy clusters would be labeled -1
print(stop_segments_clustered.cluster.unique())
stop_segments_clustered.head()

#%%
clusters_ranked_proxies_r = clusters_ranked_proxies[['cluster_id', 'proxy', 'cluster_rank']].copy()
# only need one cluster_id representing a cluster
clusters_ranked_proxies_r.drop_duplicates(subset='cluster_id', inplace=True)
# merge
stop_segments_clustered_ranked = stop_segments_clustered.merge(clusters_ranked_proxies_r, on=['cluster_id'], how='left')
print(len(stop_segments_clustered) == len(stop_segments_clustered_ranked), 'expected True')
stop_segments_clustered_ranked.cluster_rank.isna().unique() # nan (True) for noisy clusters
stop_segments_clustered_ranked
#%% look at ranks of noisy clusters
stop_segments_clustered_ranked[stop_segments_clustered_ranked['cluster_rank'].isnull()]


#%% save to csv
stop_segments_clustered_ranked.to_csv(f'Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k_workhome_nn_stops_ranked_{today}.csv', index=False)  
print(f'Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k_workhome_nn_stops_ranked_{today}.csv')






#%% add trajectory points that are not stop - based on point_id
# load preprocessed trajectory points
ftdf_df = pd.read_csv('Output_Cloaking_top100_alltime/A_1_8_03_top100_alltime_activeusers_ftdf_150kmh_noisefiltered.csv')
print(len(ftdf_df))
#check users
print(ftdf_df.uid.nunique())
#%%
# only keep users for whom stops have been detected and ranked
ftdf_df_u = ftdf_df[ftdf_df['uid'].isin(stop_segments_clustered_ranked.uid.unique())]
print(ftdf_df_u.uid.nunique())
print(ftdf_df_u.uid.nunique() == stop_segments_clustered_ranked.uid.nunique())
print(len(ftdf_df_u))

#%% add point id to ranked stop segments
print(ftdf_df_u.point_id[0]) # point_id = unix_timestamp + '_' + uid
ftdf_df_u.head()
#%%
stop_segments_clustered_ranked['point_id'] = stop_segments_clustered_ranked['unix_timestamp'].astype(str)+ '_' + stop_segments_clustered_ranked['uid']
stop_segments_clustered_ranked
#%%
print(ftdf_df_u.columns)
print(stop_segments_clustered_ranked.columns)
#%% add ranking info to preprocessed data
#ftdf_df_u_sigloc = ftdf_df_u.merge(stop_segments_clustered_ranked, on='point_id', how='left')
ftdf_df_u_sigloc = ftdf_df_u.merge(stop_segments_clustered_ranked, on=['point_id', 'uid', 'lat', 'lng','unix_timestamp', 'datetime_gmt', 'datetime_gmt_tz', 'datetime_akl_tz', 'date', 'tid', 'Year_WeekNr', 'geometry' ], how='left')

print(len(ftdf_df_u_sigloc) == len(ftdf_df_u), 'expected True')
print(ftdf_df_u_sigloc.uid.nunique()) # only have stops for 22
ftdf_df_u_sigloc

#%% clean up df
ftdf_df_u_sigloc['uid'].equals(ftdf_df_u_sigloc['hashed_id_2'])  # Returns True
ftdf_df_u_sigloc.drop(columns=['hashed_id_2', 'na'], inplace= True)
ftdf_df_u_sigloc.rename(columns={'proxy':'proxy_workhomee'}, inplace=True)
ftdf_df_u_sigloc.head()

#%% save to csv
ftdf_df_u_sigloc.to_csv(f'Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_significantLocations_{today}.csv', index=False)  
print(f'Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_significantLocations_{today}.csv')
