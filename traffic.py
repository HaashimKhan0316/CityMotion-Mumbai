import pandas as pd
import numpy as np

COLUMNS = ['Area_ID','corridor','timestamp','distance_km','travel_time_min','free_flow_min','incident','source','latitude','longitude']

def analyze(raw, area_ids):
    missing = set(COLUMNS)-set(raw.columns)
    if missing: raise ValueError('Missing columns: '+', '.join(sorted(missing)))
    d = raw[COLUMNS].copy().drop_duplicates()
    for c in ['Area_ID','corridor','source','incident']:
        d[c] = d[c].astype('string').str.strip()
    d['timestamp'] = pd.to_datetime(d.timestamp, errors='coerce', format='mixed')
    for c in ['distance_km','travel_time_min','free_flow_min','latitude','longitude']:
        d[c] = pd.to_numeric(d[c],errors='coerce')
    valid = d.Area_ID.isin(area_ids) & d.timestamp.notna() & d.corridor.notna() & d.corridor.ne('') & d.source.notna() & d.source.ne('') & d.incident.isin(['yes','no','unknown'])
    for c in ['distance_km','travel_time_min','free_flow_min']:
        valid &= d[c].gt(0) & np.isfinite(d[c])
    rejected = len(raw)-int(valid.fillna(False).sum())
    d = d[valid.fillna(False)].copy()
    d['speed_kmh'] = 60*d.distance_km/d.travel_time_min
    d['congestion_index'] = d.travel_time_min/d.free_flow_min
    d['delay_min'] = d.travel_time_min-d.free_flow_min
    d['hour'] = d.timestamp.dt.hour
    d['day_type'] = np.where(d.timestamp.dt.dayofweek>=5,'Weekend','Weekday')
    d['period'] = np.where(d.hour.between(8,10)|d.hour.between(17,20),'Peak','Off-peak')
    return d,rejected

def summary(d, keys):
    return d.groupby(keys,dropna=False).agg(observations=('speed_kmh','size'),avg_speed_kmh=('speed_kmh','mean'),congestion_index=('congestion_index','mean'),avg_travel_min=('travel_time_min','mean'),variability_sd_min=('travel_time_min','std'),avg_delay_min=('delay_min','mean')).reset_index()
