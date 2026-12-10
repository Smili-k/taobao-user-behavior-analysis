use taobao_behavior;
--  整体转化漏斗
with funnel as(
select 
count(distinct user_id)as view_users,
count(distinct case
	when first_cart_time is not null then user_id
end
)as cart_users,
count(distinct case 
	when first_buy_time is not null then user_id
end	)as buy_users
from conversion_paths
)
select 
view_users,
cart_users,
buy_users,
(view_users-cart_users)as view_to_cart_lost,
(cart_users-buy_users)as cart_to_buy_lost,
round(100.0*cart_users/nullif(view_users,0),2)as view_to_cart_pct,
round(100.0*buy_users/nullif(cart_users,0),2)as cart_to_buy_pct
from funnel;
--  按商品类目计算漏斗
with item_categories as(
select item_id,
min(category_id)as category_id
from user_behavior 
group by item_id 
having min(category_id)=max(category_id)
),
category_counts as(
select
m.category_id,
count(distinct p.user_id)as view_users,
count(distinct case
	when p.first_cart_time is not null then p.user_id
end
)as cart_users,
count(distinct case
	when p.first_buy_time is not null then p.user_id
end
)as buy_users
from conversion_paths as p
left join item_categories as m
on m.item_id=p.item_id 
group by  m.category_id
)
select 
category_id ,
view_users,
cart_users,
buy_users,
(view_users-cart_users)as view_to_cart_lost,
(cart_users-buy_users)as cart_to_buy_lost,
round(100.0*cart_users/nullif(view_users,0),2)as view_to_cart_pct,
round(100.0*buy_users/nullif(cart_users,0),2)as cart_to_buy_pct
from category_counts
order by view_users desc;

SHOW TABLES FROM taobao_behavior;

select
    user_id,
    item_id,
    IF(first_cart_time IS NOT NULL, 1, 0) AS did_cart,
    IF(first_buy_time IS NOT NULL, 1, 0) AS did_buy,
    CASE
        WHEN first_buy_after_view IS NULL THEN 0
        WHEN first_cart_time < first_buy_after_view THEN 1
        ELSE 2
    END AS purchase_path
FROM conversion_paths;