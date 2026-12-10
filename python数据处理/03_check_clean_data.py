import pandas as pd
csv_path=r"D:\淘宝用户购物行为分析\python数据处理\UserBehavior_clean.csv"
df=pd.read_csv(csv_path)
print("数据数量",len(df))