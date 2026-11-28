"""Read one consistent working-DB snapshot and compute trip-weighted KPIs."""
import duckdb


def read_marts(path):
    with duckdb.connect(str(path),read_only=True) as con:
        con.execute('BEGIN TRANSACTION')
        daily=con.execute('select * from gold.daily_revenue order by pickup_date').df()
        zones=con.execute('select * from gold.zone_performance order by total_trips desc limit 20').df()
        # Daily avg_fare is rounded; use total_fares / trip count, not mean of means.
        # Tip ratio is over fares, not an unweighted average of daily percentages.
        trips=int(daily['total_trips'].sum())
        fares=float(daily['total_fares'].sum())
        kpis={'trips':trips,'revenue':float(daily['total_revenue'].sum()),
              'avg_fare':fares/trips if trips else None,
              'tip_to_fare_pct':100*float(daily['total_tips'].sum())/fares if fares else None}
    return daily,zones,kpis
