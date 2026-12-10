import numpy as np
import pandas as pd
from pandas.core.interchange import column

csv_path=r"D:\淘宝用户购物行为分析\原始数据\UserBehavior.csv"
#查看是否导入成功
df=pd.read_csv(csv_path,header=None)
#print(df.head())
#添加列名
column_names=["user_id","item_id","category_id","behavior","timestamp"]
df.columns=column_names
#print(df.head())
#更改日期
df['timestamp']=pd.to_datetime(df['timestamp'],unit='s',utc=True).dt.tz_convert("Asia/Shanghai")
#print(df.head())
#查看用户行为类型数
print("用户行为数",df["behavior"].value_counts(dropna=False))
#检查是否有缺失值
print("缺失值数量",df.isna().sum())
#检查最晚和最早时间
print("最晚时间",df['timestamp'].max())
print("最早时间",df['timestamp'].min())
#统计越界时间数
start = pd.Timestamp("2017-11-25", tz="Asia/Shanghai")
end = pd.Timestamp("2017-12-04", tz="Asia/Shanghai")
before_start = (df["timestamp"] < start).sum()
after_end = (df["timestamp"] >= end).sum()
print("早于 11 月 25 日的记录数", before_start)
print("从 12 月 4 日起的记录数", after_end)
print("越界记录总数", before_start + after_end)
#日期范围内的记录数
in_range = (df["timestamp"] >= start)&(df["timestamp"] < end)
print("日期范围内的记录数",in_range.sum())

