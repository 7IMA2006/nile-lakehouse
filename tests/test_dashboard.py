import duckdb
import pytest
from nile_lakehouse.dashboard import read_marts


def test_kpis_weight_by_trip_counts_not_day_means(tmp_path):
    db=tmp_path/'marts.db'
    with duckdb.connect(str(db)) as c:
        c.execute('create schema gold')
        c.execute('''create table gold.daily_revenue as
            select DATE '2025-01-01' pickup_date,1 total_trips,10.0 total_fares,2.0 total_tips,12.0 total_revenue,10.0 avg_fare
            union all select DATE '2025-01-02',99,9900.0,99.0,9999.0,100.0''')
        c.execute("create table gold.zone_performance as select 'A' pickup_zone,100 total_trips")
    daily,zones,kpis=read_marts(db)
    assert len(daily)==2 and len(zones)==1
    assert kpis['trips']==100
    assert kpis['avg_fare']==pytest.approx(99.1)
    assert kpis['avg_fare']!=55
    assert kpis['tip_to_fare_pct']==pytest.approx(101/9910*100)
