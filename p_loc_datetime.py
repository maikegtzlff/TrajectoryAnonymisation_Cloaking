#%%
import pandas as pd
import datetime

#%%
def get_local_datetime(df_unix, unixcolumn = 'unix_timestamp', ltimezone= 'Pacific/Auckland'):
    df_unix['datetime_gmt'] = pd.to_datetime(df_unix[unixcolumn], unit='s')
    print('currently no timezone assigned: ', df_unix['datetime_gmt'].dt.tz is None, 'expected True')
    df_unix['datetime_gmt_tz'] = df_unix['datetime_gmt'].dt.tz_localize('UTC')
    df_unix['datetime_loc_tz'] = df_unix['datetime_gmt_tz'].dt.tz_convert(ltimezone) # works, start and end time in local time
    print('currently no timezone assigned? ', df_unix['datetime_loc_tz'].dt.tz is None, 'expected False')
    print(df_unix.dtypes)
    #return(df_unix)

   
