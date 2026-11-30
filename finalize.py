from pathlib import Path
import sqlite3
import tempfile
import pandas as pd
from traffic import analyze, summary

FILES = {'zones':'CityMotion_Final_Area_Data.csv','bus_stops':'CityMotion_Cleaned_Bus_Stops.csv','traffic_raw':'traffic_observations.csv','transit_raw':'transit_observations.csv'}

def build(root, month=None):
    root=Path(root)
    tables={k:pd.read_csv(root/v) for k,v in FILES.items() if (root/v).exists()}
    zones=tables['zones']; missing=[v for k,v in FILES.items() if k not in tables]
    d,rejected=analyze(tables['traffic_raw'],zones.Area_ID) if 'traffic_raw' in tables else (pd.DataFrame(),0)
    tables['traffic_analyzed']=d
    routes=[]; times=[]
    for name,frame in [('traffic',d),('transit',tables.get('transit_raw',pd.DataFrame()))]:
        for col in ['corridor','route','route_id','segment']:
            if col in frame and 'Area_ID' in frame:
                r=frame[['Area_ID',col]].drop_duplicates().rename(columns={col:'route_label'}); r['kind']=name+':'+col; routes.append(r)
        if 'timestamp' in frame:
            t=pd.to_datetime(frame.timestamp,errors='coerce').dropna(); times.extend(t.dt.strftime('%Y-%m-%d %H:00:00').tolist())
    tables['route_dimension']=pd.concat(routes,ignore_index=True).drop_duplicates() if routes else pd.DataFrame(columns=['Area_ID','route_label','kind'])
    tables['time_dimension']=pd.DataFrame({'hour_start':sorted(set(times))}); t=pd.to_datetime(tables['time_dimension'].hour_start); tables['time_dimension']['month']=t.dt.strftime('%Y-%m'); tables['time_dimension']['hour']=t.dt.hour
    months=sorted(d.timestamp.dt.strftime('%Y-%m').unique()) if not d.empty else []
    month=month or (months[-1] if months else 'No traffic data')
    m=d[d.timestamp.dt.strftime('%Y-%m').eq(month)] if not d.empty else d
    report=['# CityMotion | Monthly planning insight report',f'Period: {month} (IST)','**Prototype: simulated or user-supplied, not independently verified. Not live traffic.**',f'Zone records: {len(zones)}. Missing files: {", ".join(missing) or "None"}. Rejected traffic rows (all periods): {rejected}.']
    if not m.empty:
        score=summary(m,['Area_ID','corridor']).sort_values('congestion_index',ascending=False); tables['monthly_corridor_score']=score
        report += [f'Traffic observations: {len(m)}; mean speed: {m.speed_kmh.mean():.2f} km/h; mean congestion ratio: {m.congestion_index.mean():.2f}; mean delay: {m.delay_min.mean():.2f} min.', '## Priority corridors', *[f'- {r.Area_ID} / {r.corridor}: ratio {r.congestion_index:.2f}, n={r.observations}. Validate with field surveys before signal or capacity changes.' for r in score.head(5).itertuples()]]
    else: report.append('No valid traffic observations for this period.')
    tr=tables.get('transit_raw',pd.DataFrame()); report += ['## Transit planning',f'Transit source rows (all periods): {len(tr)}. Review punctuality, load and service gaps in the Public Transport Effectiveness tab; these raw counts are not monthly performance metrics.','## Next actions','Validate route boundaries, collect measured GPS/sensor and transit schedule data, evaluate service frequency and signal coordination, and connect an authenticated live feed.']
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'citymotion.sqlite'
        with sqlite3.connect(p) as con:
            for name,frame in tables.items():
                if len(frame.columns): frame.to_sql(name,con,index=False,if_exists='replace')
            con.execute('CREATE INDEX zone_id ON zones(Area_ID)')
        db=p.read_bytes()
    return db,'\n\n'.join(report),months,tables

def show_final(root):
    import streamlit as st
    st.header('Integrated dataset and monthly report')
    st.caption('Whole-project exports; independent of sidebar filters and temporary uploads.')
    try:
        db,report,months,tables=build(root)
        if months:
            month=st.selectbox('Report month',months,index=len(months)-1)
            if month!=months[-1]: db,report,_,tables=build(root,month)
        st.dataframe(pd.DataFrame([{'Table':k,'Rows':len(v)} for k,v in tables.items()]))
        st.markdown(report)
        st.download_button('Download integrated SQLite database',db,'citymotion.sqlite','application/octet-stream')
        st.download_button('Download monthly planning report',report,'monthly_planning_report.md','text/markdown')
    except Exception as e: st.error(f'Final export failed: {e}')

if __name__=='__main__':
    root=Path(__file__).parent
    db,report,_,_=build(root)
    (root/'citymotion.sqlite').write_bytes(db)
    (root/'monthly_planning_report.md').write_text(report,encoding='utf-8')
    print('Database and report generated.')
