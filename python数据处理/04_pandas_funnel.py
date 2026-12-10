import pandas as pd
# 逐桶重建转化路径，返回类目人数、购买路径数和整体人数。
def summarize_bucket(bucket_path, category_map):
    df = pd.read_csv(bucket_path)
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True).dt.tz_convert("Asia/Shanghai")
    # 只用 12 月 3 日零点前的首次浏览作为起点，为每条路径留足 24 小时。
    cutoff = pd.Timestamp("2017-12-03 00:00:00", tz="Asia/Shanghai")
    views=df[(df["behavior"]=="pv")&(df["timestamp"]<cutoff)]
    first_views=views.groupby(["user_id","item_id"],as_index=False)["timestamp"].min()
    first_views=first_views.rename(columns={"timestamp":"first_view_time"})
    # 同一用户、同一商品，匹配严格晚于首次浏览且在 24 小时内的首次加购。
    cart=df[df["behavior"]=="cart"]
    cart=cart.rename(columns={"timestamp":"cart_time"})
    matched=cart.merge(first_views,on=["user_id","item_id"],how="inner")
    gap=matched["cart_time"]-matched["first_view_time"]
    valid_carts=matched[(gap>pd.Timedelta(0))&(gap<=pd.Timedelta(hours=24))]
    first_carts=valid_carts.groupby(["user_id","item_id"],as_index=False)["cart_time"].min()
    # 保留所有浏览路径，没有有效加购时 cart_time 为 NaT。
    paths=first_views.merge(first_carts,on=["user_id","item_id"],how="left")
    # 先找浏览后 24 小时内的购买，再从中找严格晚于加购的购买。
    buy=df[df["behavior"]=="buy"]
    buy=buy.rename(columns={"timestamp":"buy_time"})
    matched_buys = buy.merge(paths, on=["user_id", "item_id"], how="inner")
    buy_gap = matched_buys["buy_time"] - matched_buys["first_view_time"]
    buy_after_view=matched_buys[(buy_gap>pd.Timedelta(0))&(buy_gap<=pd.Timedelta(hours=24))]
    is_after_cart = buy_after_view["buy_time"]>buy_after_view["cart_time"]
    buy_after_cart=buy_after_view[is_after_cart]
    # 分别取两种条件下的首次购买，用于购买路径分类和漏斗统计。
    first_buys_after_view=buy_after_view.groupby(["user_id","item_id"],as_index=False)["buy_time"].min()
    first_buys_after_cart=buy_after_cart.groupby(["user_id","item_id"],as_index=False)["buy_time"].min()
    first_buys_after_view = first_buys_after_view.rename(
        columns={"buy_time": "first_buy_after_view"}
    )
    first_buys_after_cart = first_buys_after_cart.rename(
        columns={"buy_time": "first_buy_time"}
    )
    paths=paths.merge(first_buys_after_view,on=["user_id","item_id"],how="left")
    paths=paths.merge(first_buys_after_cart,on=["user_id","item_id"],how="left")
    # 只对有购买的用户与商品组合分类，判断首次购买前是否观察到更早的加购。
    purchased_paths = paths[paths["first_buy_after_view"].notna()]
    cart_before_purchase=(purchased_paths["first_buy_after_view"]>purchased_paths["cart_time"])
    counts = cart_before_purchase.value_counts().reindex([True, False], fill_value=0)

    purchase_summary = pd.DataFrame({
        "path_type": ["首次购买前观察到加购", "首次购买前未观察到加购"],
        "path_count": counts.to_numpy(),
    })

    purchase_summary["path_pct"] = (
        purchase_summary["path_count"] / counts.sum() * 100
    ).round(2)


    # 用全量商品映射补上类目。dropna=False 保留类目未能唯一确定的路径组。
    category_paths=paths.merge(category_map,on=["item_id"],how="left")
    view_users = category_paths.groupby("category_id", dropna=False)["user_id"].nunique()
    cart_paths = category_paths[category_paths["cart_time"].notna()]
    cart_users = cart_paths.groupby("category_id", dropna=False)["user_id"].nunique()
    buy_paths = category_paths[category_paths["first_buy_time"].notna()]
    buy_users = buy_paths.groupby("category_id", dropna=False)["user_id"].nunique()
    category_funnel = pd.concat(
        [view_users, cart_users, buy_users],
        axis=1,
        keys=["view_users", "cart_users", "buy_users"],
    ).fillna(0).astype(int)
    views = category_funnel["view_users"]
    carts = category_funnel["cart_users"]

    category_funnel["view_to_cart_lost"] = views - carts
    category_funnel["view_to_cart_pct"] = (
        carts / views.where(views > 0) * 100
    ).round(2)
    buys = category_funnel["buy_users"]

    category_funnel["cart_to_buy_lost"] = carts - buys
    category_funnel["cart_to_buy_pct"] = (
        buys / carts.where(carts > 0) * 100
    ).round(2)

    # 按用户去重得到桶内整体人数，供最终与 MySQL 的结果对账。
    overall_counts = pd.Series({
        "view_users": paths["user_id"].nunique(),
        "cart_users": paths.loc[paths["cart_time"].notna(), "user_id"].nunique(),
        "buy_users": paths.loc[paths["first_buy_time"].notna(), "user_id"].nunique(),
    })

    return category_funnel[["view_users", "cart_users", "buy_users"]], counts, overall_counts
output_dir = r"D:\淘宝用户购物行为分析\python数据处理"
input_dir = fr"{output_dir}\全量准备"
category_map = pd.read_csv(fr"{input_dir}\item_category_map.csv")

category_results = []
purchase_results = []
overall_results = []

# 每次只加载一个桶，保留汇总计数供最终合并。
for bucket in range(64):
    bucket_path = fr"{input_dir}\bucket_{bucket:02d}.csv"
    category_counts, purchase_counts, overall_counts = summarize_bucket(
        bucket_path, category_map
    )
    category_results.append(category_counts)
    purchase_results.append(purchase_counts)
    overall_results.append(overall_counts)
    print(f"已处理 {bucket + 1}/64 个桶", flush=True)

overall = pd.concat(overall_results, axis=1).sum(axis=1)
print("全量整体人数\n", overall)
assert overall.tolist() == [983842, 302295, 30913], "整体人数与 MySQL 基准不一致"

# 同一个用户只属于一个桶，因此同一类目在各桶的去重人数可以相加。
funnel = pd.concat(category_results).groupby(level=0, dropna=False).sum().reset_index()
funnel["category_id"] = funnel["category_id"].astype("Int64")

views = funnel["view_users"]
carts = funnel["cart_users"]
buys = funnel["buy_users"]

assert ((views >= carts) & (carts >= buys)).all(), "类目漏斗人数顺序异常"

# 用全量人数重算流失和转化率，分母为零时保留空值。
funnel["view_to_cart_lost"] = views - carts
funnel["cart_to_buy_lost"] = carts - buys
funnel["view_to_cart_pct"] = (carts / views.where(views > 0) * 100).round(2)
funnel["cart_to_buy_pct"] = (buys / carts.where(carts > 0) * 100).round(2)
funnel = funnel.sort_values("view_users", ascending=False)

# 合计各桶的两类购买路径数，再用全量路径数计算占比。
counts = pd.concat(purchase_results, axis=1).sum(axis=1)
counts = counts.reindex([True, False], fill_value=0)

purchase_summary = pd.DataFrame({
    "path_type": ["首次购买前观察到加购", "首次购买前未观察到加购"],
    "path_count": counts.to_numpy(dtype=int),
})
purchase_summary["path_pct"] = (
    purchase_summary["path_count"] / counts.sum() * 100
).round(2)

# 对账通过后导出 Power BI 使用的两张汇总表。
funnel.to_csv(fr"{output_dir}\category_funnel.csv", index=False, encoding="utf-8-sig")
purchase_summary.to_csv(fr"{output_dir}\purchase_paths.csv", index=False, encoding="utf-8-sig")

print("类目漏斗行数", len(funnel))
print(purchase_summary.to_string(index=False))
print("两张正式 CSV 已导出")