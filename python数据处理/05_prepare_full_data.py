import os
import pandas as pd

csv_path = r"D:\淘宝用户购物行为分析\python数据处理\UserBehavior_clean.csv"

output_dir = r"D:\淘宝用户购物行为分析\python数据处理\全量准备"
# 要求使用新目录，避免把本次结果追加到已有的桶文件。
os.makedirs(output_dir, exist_ok=False)

event_columns = ["user_id", "item_id", "behavior", "timestamp"]
written_buckets = set()
item_ranges = None
total_read = 0
total_written = 0

# 按批读取清洗后的 CSV，同时准备用户桶和全量商品类目映射。
with pd.read_csv(csv_path, chunksize=2_000_000) as reader:
    for batch_no, chunk in enumerate(reader, start=1):
        total_read += len(chunk)

        # 计算每件商品到目前为止的最小、最大类目 ID。
        batch_ranges = chunk.groupby("item_id", sort=False)["category_id"].agg(["min", "max"])
        # 合并历史和本批的类目范围，用于识别跨批次的类目冲突。
        if item_ranges is None:
            item_ranges = batch_ranges
        else:
            item_ranges = pd.concat([item_ranges, batch_ranges]).groupby(
                level=0, sort=False
            ).agg({"min": "min", "max": "max"})

        # 同一个用户的浏览、加购和购买始终写到同一个桶。
        events = chunk.loc[chunk["behavior"].isin(["pv", "cart", "buy"]), event_columns]
        # 按用户 ID 取余分桶，使同一用户的所有相关行为保存在一起。
        bucket_ids = events["user_id"] % 64
        for bucket, rows in events.groupby(bucket_ids, sort=False):
            # 首次写入时输出表头，后续批次只追加数据行。
            first_write = bucket not in written_buckets
            rows.to_csv(
                fr"{output_dir}\bucket_{bucket:02d}.csv",
                mode="w" if first_write else "a",
                header=first_write,
                index=False,
            )
            written_buckets.add(bucket)

        total_written += len(events)
        print(f"第 {batch_no} 批完成，累计写入 {total_written:,} 行", flush=True)

# 全量扫描完成后，仅导出最小与最大类目 ID 相同的商品。
same_category = item_ranges["min"] == item_ranges["max"]
category_map = item_ranges.loc[same_category, ["min"]].rename(
    columns={"min": "category_id"}
)
category_map.to_csv(fr"{output_dir}\item_category_map.csv", index_label="item_id")

# 打印行数、桶数和类目冲突数，核对准备结果。
print("读取行数", total_read)
print("分桶写入行数", total_written)
print("桶数", len(written_buckets))
print("唯一类目商品数", len(category_map))
print("类目冲突商品数", (~same_category).sum())