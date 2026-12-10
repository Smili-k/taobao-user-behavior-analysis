--  创建数据库
create database taobao_behavior;
use taobao_behavior;
show tables;
--  创建表
create table user_behavior(
user_id int not null,
item_id int not null,
category_id int not null,
behavior varchar(4) not null,
event_time datetime not null 
);
describe user_behavior;
--  检查10行数据
select 
user_id,item_id,category_id,behavior,event_time
from user_behavior
limit 10;
--  核对行数
select 
count(*)as record
from user_behavior
--  按行为类型统计记录数
select
behavior,
count(*)as record_count,
count(distinct user_id)as user_count
from user_behavior
group by behavior
order by record_count desc;
--  小样本转化路径
--  找首次浏览
select 
user_id,
item_id,
min(event_time)as first_view_time
from(
select
user_id,
item_id,
behavior,
event_time
from user_behavior
limit 1000
)as sample_data
where behavior='pv'
group by user_id,item_id;
--  找首次浏览后的加购
with sample_data as(
select 
user_id,
item_id,
behavior,event_time
from user_behavior
limit 1000
)
select behavior, event_time
from sample_data
where user_id = 1000
  and item_id = 5120034
  and behavior IN ('pv', 'cart', 'buy')
order by event_time;
--  验证找加购后的购买
select MIN(event_time) AS first_buy_time
from (
    select '2017-11-25 09:30:00' AS event_time
    union all select '2017-11-25 11:00:00'
    union all select '2017-11-26 10:00:00'
) as sample_buys
where event_time > '2017-11-25 10:00:00'
  and event_time <= '2017-11-26 09:00:00';
--  创建索引
create index idx_user_item_behavior_timealter on user_behavior(user_id,item_id,behavior,event_time);
show index from user_behavior;
--  创建新表
create table first_view as
select user_id,
item_id,
min(event_time)as first_view_time
from user_behavior
where behavior='pv'
and event_time<'2017-12-03 00:00:00'
group by user_id,item_id;
--  查看数据
select *
from first_view
limit 10;
--  首次浏览记录匹配加购
create table conversion_paths as
with sample_carts as(
select 
v.user_id,
v.item_id,
v.first_view_time,
min(c.event_time)as first_cart_time
from first_view as v
left join user_behavior as c
	on c.user_id=v.user_id
	and c.item_id=v.item_id
	and c.behavior='cart'
	and c.event_time>v.first_view_time
	and c.event_time<=v.first_view_time+interval 24 hour
group by v.user_id,v.item_id,v.first_view_time
)
select 
c.user_id,
c.item_id,
c.first_view_time,
c.first_cart_time,
 MIN(CASE
        WHEN b.event_time > c.first_cart_time THEN b.event_time
    END) AS first_buy_time,
 MIN(b.event_time) AS first_buy_after_view
from sample_carts as c
left join user_behavior as b
	on b.user_id=c.user_id 
	and b.item_id=c.item_id 
	and b.behavior='buy'	
	and b.event_time>c.first_view_time 
	and b.event_time<=c.first_view_time + interval 24 hour 
group by c.user_id,c.item_id,c.first_view_time,c.first_cart_time;	
--  检查数据
select *
from conversion_paths
limit 10;
