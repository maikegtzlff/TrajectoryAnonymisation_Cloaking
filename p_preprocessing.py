#%%
import pandas as pd
import datetime as dt

#%% get basic stats on raw trajectory
def get_traj_stats(dataset, df, uidcol,datetimecol='datetime_loc_tz'):
    if df is None:
        print(f'df {df} has no data')
    else:
        stats_dict = {'dataset':[dataset],
                      'nr_traj_pts': [len(df)],
                      'nr_users': [df[uidcol].nunique()],
                      'duration': [df[datetimecol].max() - df[datetimecol].min()],
                      'min_data_collection': [df[datetimecol].min()],
                      'max_data_collection': [df[datetimecol].max()]}
        return(pd.DataFrame.from_dict(stats_dict))

#%% add trajectory id and point id to df
def get_point_id(df, uidcol, datetimecol, datimeid):
    # get date only for trajectory id
    df['date'] = df[datetimecol].dt.date
    # combine date and hashed_id for trajectory id - one trajectory per user and day
    df['trajectory_id'] = df['date'].astype(str).str.replace('-', '') + '_' + df[uidcol]
    # add point id to trajectory point
    df['point_id'] = df[datimeid].astype(str) + '_' + df[uidcol]
    df.head()


#%% find active users
# must have a minimum number of points within a certain daily time range
# i.e., 12 points between 8 am and 8pm daily, for at least 14 days (~ 1 point per hour)
def get_active_users(df, mindactive=14, minhour=8, maxhour=20, minpointsd=12):
    # active users = min 12 points between 8 am and 8pm
    df['hour'] = df['datetime'].dt.hour
    # number of trajectory points by hour of day
    h_dailypts_u = df.groupby(['uid','date', 'hour'])['point_id'].count().to_frame().reset_index() 
    # get trajectory points between 8 am and 8pm
    h8t8_dailypts_u =h_dailypts_u[(h_dailypts_u['hour'] >= minhour) & (h_dailypts_u['hour'] <= maxhour)]
    # hour count by date must be at least 12
    h12_dailypts_u = h8t8_dailypts_u.groupby(['uid','date'])['point_id'].count().to_frame().reset_index()
    # only keep thouse with min number of counts (12) -  min 12 points anytime between 8 am and 8pm
    h12_a_dailypts_u = h12_dailypts_u[(h12_dailypts_u['point_id'] >= minpointsd)]
    # select users with more days of activity than threshold
    active_users_d = h12_a_dailypts_u.groupby(['uid'])['date'].count().to_frame().reset_index()
    active_users = active_users_d.loc[active_users_d['date'] >= mindactive] # date = number of days with at least 12 trajectory points between 8am and 8pm
    
    # get full trajectory info for these users
    df_ndf_active = df[df['uid'].isin(active_users.uid.unique())]
    print('number of users removed from noise filtered sample', df.uid.nunique() - df_ndf_active.uid.nunique())

    if df_ndf_active.empty:
        print('df is empty')
    else:
        return(df_ndf_active)
