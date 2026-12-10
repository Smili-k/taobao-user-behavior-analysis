import csv

import pandas as pd
import numpy as np
csv_path=r"D:\淘宝用户购物行为分析\原始数据\UserBehavior.csv"
output_path = r"D:\淘宝用户购物行为分析\python数据处理\UserBehavior_clean.csv"
#分批读取csv
reader = pd.read_csv(csv_path,header=None,chunksize=100000)
print(type(reader))
total_keep=0
#循环筛选
for  batch_no, chunk in enumerate(reader):
#验证是否读取了10万行
#print(len(chunk))
#print(chunk.head())
#添加列名
    chunk.columns=["user_id","item_id","category_id","behavior","timestamp"]
#转换日期
    chunk["timestamp"]=pd.to_datetime(chunk["timestamp"],unit='s',utc=True).dt.tz_convert("Asia/Shanghai")
#print(chunk.head())
#筛选第一批数据
    start=pd.Timestamp("2017-11-25",tz="Asia/Shanghai")
    end=pd.Timestamp("2017-12-04",tz="Asia/Shanghai")
    in_range=(chunk["timestamp"]>=start)&(chunk["timestamp"]<end)
    clean_chunk=chunk[in_range]
    clean_chunk.to_csv(
        output_path,
        mode="w" if batch_no == 0 else "a",
        header=(batch_no == 0),
        index=False,
    )
    total_keep+=len(clean_chunk)
#print("筛选前",len(chunk))
#print("筛选后",len(clean_chunk))
print("保留全行数",total_keep)



