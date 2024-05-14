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
def get_active_users(df, datetimecol, uidcol, countcol, wactivity=70):
    # users must have at least 70 weekly trajectory points for clustering 
    # get week number by year
    df['Year_WeekNr'] = df[datetimecol].dt.isocalendar().year.astype('str') + '_' + df[datetimecol].dt.isocalendar().week.astype('str')
    user_count = df.groupby([uidcol, 'Year_WeekNr'])[countcol].count().reset_index().sort_values(countcol, ascending=False)
    user_count.rename(columns={countcol: 'weeklypts_u_raw'}, inplace=True, errors="raise")
    # number of users not fulfilling criteria
    print(f'number of users with less than at least {wactivity} trajectory points in a week in sample', user_count[user_count['weeklypts_u_raw'] <wactivity][uidcol].nunique())
    # identify users with at least one week with less than 70 trajectory points
    user_LowWeeklyAcitivty = user_count[user_count['weeklypts_u_raw'] <wactivity][uidcol].unique()
    df_activeusers = df[~df[uidcol].isin(user_LowWeeklyAcitivty)]
    #print(df[uidcol].nunique() - df_activeusers[uidcol].nunique() == user_count[user_count['weeklypts_u_raw'] < wactivity][uidcol].nunique())
    print('Number of users deleted/ with less than 70 points in at leas one week', user_count[user_count['weeklypts_u_raw'] < wactivity][uidcol].nunique()) 
    print('Number of users with more than 70 points in each week', df_activeusers[uidcol].nunique())
    return(df_activeusers)