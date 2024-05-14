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


#%% find most active user/ users with most trajectory points (to reduce data sample)
def get_active_users(df, mindactive=14, minpointsd=None):
    # users must have at least 7 or 14 days of data within the sample 
    dailypts_u = df.groupby(['uid','date'])['point_id'].count().to_frame().reset_index() # number of points per day per user
    
    # optional: minimum number of points recorded in a day
    if minpointsd != None:
        df_u = dailypts_u.loc[dailypts_u['point_id'] >= minpointsd]
        print('number of days removed from sample', df.date.nunique() - df_u.date.nunique())
    else:
        df_u = dailypts_u.copy()

    days_u_active = df_u['uid'].value_counts().to_frame().reset_index().sort_values(by=['count']) # number of days with at least one point by user
    # select users with more days of activity than threshold
    active_users = days_u_active.loc[days_u_active['count'] >= mindactive]
    df_ndf_active = df[df['uid'].isin(active_users.uid.unique())]
    print('number of users removed from sample', df.uid.nunique() - df_ndf_active.uid.nunique())
    
    if df_ndf_active.empty:
        print('df is empty')
    else:
        return(df_ndf_active)


