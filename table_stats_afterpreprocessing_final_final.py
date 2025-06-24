#%%
import pandas as pd
import geopandas as gpd
#%%
#Bng = gpd.read_parquet("//tsclient/R/AdvancedCloaking/Beijing_control/geolife_clipped_preprocessed_final.parquet")
#Geolife = gpd.read_parquet("//tsclient/R/AdvancedCloaking/data/Geolife_preprocessed/traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog_studyarea_final/traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog_studyarea_final.parquet")
akl = gpd.read_parquet("//tsclient/R/AdvancedCloaking/data/UberMedia/traj_gdf_nf_active_desc_stps_senpts_rmvd.parquet")


#%% to get Geolife filtered users
from pathlib import Path

folder_path = Path("D:/output_final/trajectories_noisefiltered/Geolife_all/traj_byUser")
file_list = [f.name for f in folder_path.iterdir() if f.is_file()]

print(file_list)
#
import re
ids = [int(re.search(r'u(\d+)_traj', name).group(1)) for name in file_list]
#
Geolife = Bng[Bng['uid'].isin(ids)]

import pandas as pd
Bng = pd.DataFrame()


#%% number of users (99 Auckland, 90 Beijing, 93 Geolife)
akl.uid.nunique() # geolife, 98 -i.e., some user too many

#%% number of trajectories (26,895 Auckland, 10,369 Geolife)
Geolife.tid.nunique()
#%% number of trajectory points (13,900,511 for Auckland, 22,492,182 for Geolife)
Geolife.point_id.nunique() # 22492071 now

#%% days with data
import pandas as pd

def calculate_data_coverage(gdf, date_col='date'):
    """
    Calculate percentage of unique days with data in a GeoDataFrame.

    Parameters:
        gdf (GeoDataFrame): The GeoDataFrame containing a date column.
        date_col (str): The name of the column with datetime values.

    Returns:
        dict: Dictionary with min_date, max_date, days_between, days_with_data, and percent_coverage.
    """
    # Ensure datetime format
    gdf[date_col] = pd.to_datetime(gdf[date_col])

    min_date = gdf[date_col].min().date()
    max_date = gdf[date_col].max().date()
    days_between = (max_date - min_date).days + 1

    days_with_data = gdf[date_col].dt.date.nunique()
    percent_coverage = (days_with_data / days_between) * 100

    return {
        "min_date": min_date,
        "max_date": max_date,
        "days_between": days_between,
        "days_with_data": days_with_data,
        "percent_coverage": round(percent_coverage, 2)
    }

calculate_data_coverage(Geolife, 'datetime_loc_tz')
#%% only start in April 2007 
start_date = pd.Timestamp('2007-04-01', tz='Asia/Shanghai')
# Filter
Geolife_april07 = Geolife[Geolife['datetime_loc_tz'] >= start_date]

print(len(Geolife))
print(len(Geolife_april07))
calculate_data_coverage(Geolife_april07, 'datetime_loc_tz')
#%%
Geolife_april07=pd.DataFrame()

#%% distance stats
import pandas as pd

def compute_user_lengths(gdf, uid_col='uid', tid_col='tid', length_col='length_m_June25', time_col='datetime_loc_tz'):
    """
    Computes total and median trajectory lengths by user, both overall and by month.

    Parameters:
        gdf (GeoDataFrame): Input data with unique trajectory IDs, lengths, and timestamps.
        uid_col (str): Column name for user ID.
        tid_col (str): Column name for trajectory ID.
        length_col (str): Column name for length in meters.
        time_col (str): Column name for datetime of trajectory.

    Returns:
        dict with:
            - total_length_by_user: DataFrame with total length per user
            - total_length_median_km: float, median of total lengths (km)
            - monthly_totals: DataFrame with total length per user per month
            - monthly_median_km: float, median monthly length (km)
    """
    # Drop duplicate trajectories
    gdf_tid = gdf.drop_duplicates(subset=tid_col).copy()

    # Ensure datetime
    gdf_tid[time_col] = pd.to_datetime(gdf_tid[time_col])

    # --- Overall total length per user ---
    total_length_by_user = (
        gdf_tid.groupby(uid_col)[length_col]
        .sum()
        .reset_index()
    )
    total_length_median_km = total_length_by_user[length_col].median() / 1000

    # --- Monthly total length per user ---
    gdf_tid['year_month'] = gdf_tid[time_col].dt.to_period('M').astype(str)

    monthly_totals = (
        gdf_tid.groupby([uid_col, 'year_month'])[length_col]
        .sum()
        .reset_index()
    )
    monthly_median_km = monthly_totals[length_col].median() / 1000

    return {
        'total_length_median_km': round(total_length_median_km,2),
        'monthly_median_km': round(monthly_median_km,2)
    }

#%%
from movingpandas import TrajectoryCollection
Geolife_mpd = TrajectoryCollection(Geolife, traj_id_col='tid', t='datetime_gmt_tz')

# Step 1: Build a lookup of trajectory lengths
length_lookup = {
    traj.id: traj.get_length()
    for traj in Geolife_mpd.trajectories
}

# Step 2: Map it to your original GeoDataFrame
Geolife['length_m_June25'] = Geolife['tid'].map(length_lookup)
compute_user_lengths(Geolife)




#%%
#%% median samplying rate by user
# min, max, median, std - all time and monthly
from movingpandas import TrajectoryCollection

# Assume traj_collection is your TrajectoryCollection

# 1. Add timedelta to each trajectory
for traj in Geolife_mpd.trajectories:
    traj.add_timedelta(overwrite=True)

# 2. Collect all updated DataFrames
dfs = [traj.df for traj in Geolife_mpd.trajectories]

# 3. Concatenate them into one GeoDataFrame
from geopandas import GeoDataFrame
gdf_with_timedelta = GeoDataFrame(pd.concat(dfs), crs=Geolife_mpd.trajectories[0].df.crs)

gdf_with_timedelta['timedelta_seconds'] = gdf_with_timedelta['timedelta'].dt.total_seconds()

timedelta_by_user = gdf_with_timedelta.groupby('uid')['timedelta_seconds'].agg(['median']).reset_index()
# min, median, max etc of median sampling rate by user
gdf_with_timedelta['timedelta_seconds'].agg(['min', 'median', 'max', 'std'])

#%% monthly
gdf_with_timedelta['year_month'] = gdf_with_timedelta['datetime_loc_tz'].dt.to_period('M').astype(str)
timedelta_by_user_monthly = gdf_with_timedelta.groupby(['uid', 'year_month'])['timedelta_seconds'].agg(['median']).reset_index()
timedelta_by_user_monthly['median'].agg(['min', 'median', 'max', 'std'])

#%% trajectories (%) with sampling rates under 5% 
short_intervals = gdf_with_timedelta[gdf_with_timedelta['timedelta_seconds'] <= 5]

percent_short = (len(short_intervals) / len(gdf_with_timedelta)) * 100
percent_short


#%%

#%% rog - scikit - crashes kernel
import skmob
from skmob.measures.individual import radius_of_gyration

tdf = skmob.TrajDataFrame(Geolife, latitude='lat_4326', longitude='lng_4326', datetime='datetime_loc_tz', user_id='uid')
rg_df = radius_of_gyration(tdf)

print(rg_df.head())
#%%
rg_df.radius_of_gyration.median()



#%% try batchprocessing
import pandas as pd
import skmob
from skmob.measures.individual import _radius_of_gyration_individual
from tqdm import tqdm

# Keep only needed columns and optimize types
akl['year_month'] = akl['datetime_loc_tz'].dt.to_period('M').astype(str)
akl['uid_yearmonth'] = akl['uid'].astype('str') + '_' + akl['year_month']

df = akl[['uid', 'uid_yearmonth', 'lat_4326', 'lng_4326', 'datetime_loc_tz']].copy()
akl = pd.DataFrame()

df['lat_4326'] = df['lat_4326'].astype('float32')
df['lng_4326'] = df['lng_4326'].astype('float32')
df['uid'] = df['uid'].astype('category')
df['uid_yearmonth'] = df['uid_yearmonth'].astype('category')
df['datetime_loc_tz'] = pd.to_datetime(df['datetime_loc_tz']).dt.tz_localize(None)

#%%
# Group by user and compute RoG individually
results = []
for uid, group in tqdm(df.groupby('uid'), total=df['uid'].nunique()):
    if len(group) < 2:
        continue
    tdf = skmob.TrajDataFrame(group, latitude='lat_4326', longitude='lng_4326',
                              datetime='datetime_loc_tz', user_id='uid')
    try:
        rog = _radius_of_gyration_individual(tdf)
        results.append((uid, rog))  # <- store both UID and ROG
    except Exception as e:
        print(f"Skipping UID {uid} due to error: {e}")

# Convert results to DataFrame
rg_df = pd.DataFrame(results, columns=['uid', 'radius_of_gyration'])

#%%
print('overall rog')
rg_df.radius_of_gyration.median()

##%% monthly RoG
