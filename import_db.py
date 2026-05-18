import pandas as pd
from sqlalchemy import create_engine

df = pd.read_csv(r'student-performance_cleanv2.csv')

engine = create_engine(
    'mysql+pymysql://root:dedyas123@localhost/LATIHAN_AI'
)

df.to_sql(
    'students',
    con=engine,
    if_exists='replace',
    index=False
)

print(f'Berhasil import {len(df)} data ke MySQL')