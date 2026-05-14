import os
import pandas as pd
from sqlalchemy import create_engine
from dotenv import load_dotenv

load_dotenv()

#Creacion del Engine / conexion a postgreSQL

engine = create_engine (f"postgresql+psycopg2://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}@localhost/trades_db")

df_trades = pd.read_sql("select * from trades", engine)


df_countries = pd.read_json('src/country_data.json') 



df_codes = pd.read_csv('src/hs_code.csv')

df_parents = df_codes[df_codes['Level']==2].copy()



# Transformacion/limpieza

def clean_code(text):
    text = str(text)
    parent_code = None

    if len(text) ==11:
        code = text[:5]
        parent_code = text[:1]
    else:
        code = text[:6]
        parent_code = text[:2]
    try:
        parent = df_parents[df_parents['Code_comm']==parent_code]['Description'].values[0]
    except:
        parent = None
    return (code,parent) 
df_codes = df_codes[df_codes['Code_comm'].notnull()]


df_codes[['clean_code','parent_description']]= df_codes.apply(lambda x : clean_code(x['Code']),axis=1,result_type='expand')


df_codes = df_codes[df_codes['clean_code'].notnull()][['clean_code','Description','parent_description']]

df_codes['id_code'] = df_codes.index + 1
df_codes['id_code'] = df_codes['id_code'].astype('int64')

#Limpieza de Countrys

df_countries = df_countries[['alpha-3','country','region', 'sub-region']] 
df_countries = df_countries[df_countries['alpha-3'].notnull()]
df_countries['id_country'] = df_countries.index + 1
df_trades['comm_code'] = df_trades['comm_code'].astype(str)


#Merge sobre postgres

df_trades_clean = df_trades.merge(df_codes[['clean_code','id_code']],how='left',left_on='comm_code',right_on='clean_code')

df_trades_clean = df_trades_clean.merge(df_countries[['alpha-3','id_country']],how='left',left_on='country_code',right_on='alpha-3')


#Dim tables
def create_dim(data,id_name):
    list_keys = []
    value = 1
    for _ in data:
        list_keys.append(value)
        value+=1
    return pd.DataFrame({id_name:list_keys,
                         'values':data})
    
df_quantity = create_dim(df_trades_clean['quantity_name'].unique(),'id_quantity')
df_flow = create_dim(df_trades_clean['flow'].unique(),'id_flow')
df_year = create_dim(df_trades_clean['year'].unique(),'id_year')

df_trades_clean = df_trades_clean.merge(df_quantity,how='left', left_on='quantity_name',right_on='values')
df_trades_clean = df_trades_clean.merge(df_flow,how='left', left_on='flow',right_on='values')
df_trades_clean = df_trades_clean.merge(df_year,how='left', left_on='year',right_on='values')

df_trades_clean['id_trades'] = df_trades_clean.index + 1
df_trades_final = df_trades_clean[['id_trades','trade_usd','kg','quantity', 'id_code', 'id_country', 'id_quantity', 'id_flow', 'id_year']].copy()

df_countries = df_countries[['id_country', 'alpha-3', 'region', 'sub-region']]
df_codes = df_codes[['id_code', 'clean_code', 'Description', 'parent_description']]
