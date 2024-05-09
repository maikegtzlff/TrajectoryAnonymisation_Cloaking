#%%
import pandas as pd

#%%
def load_UberNear(path, columns = ['nzl', 'hashed_id', 'latitude', 'longitude', 'unix_timestamp', 'geom', 'na', 'hashed_id_2']):
    df = pd.read_csv(path, header=None, sep='\t', names=columns)
    # drop duplicate columns
    if df.hashed_id.equals(df.hashed_id_2) == True:
        df.drop(columns=['na', 'hashed_id_2'], inplace=True)
    else:
        print('no duplicate hashed_id')
    return(df)

