import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path
st.set_page_config(page_title="CityMotion",layout="wide")
st.title("CityMotion | Mumbai & Navi Mumbai")
st.caption("16-area transport data explorer. Bus stops are text-matched candidates, not verified area boundaries. Vehicle counts are unverified baseline values.")
root=Path(__file__).parent
areas=pd.read_csv(root/'CityMotion_Final_Area_Data.csv')
stops=pd.read_csv(root/'CityMotion_Cleaned_Bus_Stops.csv')
choices=areas['Area_Standardized'].tolist()
selected=st.sidebar.multiselect('Select project areas',choices,default=choices)
a=areas[areas.Area_Standardized.isin(selected)]
s=stops[stops.Area_ID.isin(a.Area_ID)]
c1,c2,c3=st.columns(3)
c1.metric('Selected areas',len(a));c2.metric('Candidate records',len(s));c3.metric('Unique source IDs',s.stop_id.nunique())
st.subheader('Candidate matches by area')
fig=px.bar(a.sort_values('Candidate_Stop_Count'),x='Candidate_Stop_Count',y='Area_Standardized',orientation='h',labels={'Candidate_Stop_Count':'Candidate source records','Area_Standardized':'Area'})
st.plotly_chart(fig,use_container_width=True)
st.subheader('Source stop coordinates (not verified area boundaries)')
geo=s[pd.to_numeric(s.stop_lat,errors='coerce').between(-90,90)&pd.to_numeric(s.stop_lon,errors='coerce').between(-180,180)]
if len(geo):st.map(geo,latitude='stop_lat',longitude='stop_lon')
else:st.info('No valid coordinates for current selection')
st.subheader('Area summary');st.dataframe(a,use_container_width=True)
st.subheader('Bus stop candidate records');st.dataframe(s[['Area_ID','Project_Area','stop_id','stop_name','stop_lat','stop_lon']],use_container_width=True)
st.download_button('Download selected area data',a.to_csv(index=False).encode(),'citymotion_selected_areas.csv','text/csv')
st.info('Traffic speed, congestion and travel times require independently verified observations. No such measurements are claimed here.')
