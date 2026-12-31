"""Optional local Streamlit front end. CSV examples and definitions in README."""
from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from floodplan.mbe import Tank, aquifer, cole
from floodplan.mbe.diagnostics import hall, chan
from floodplan.sim.analytical import welge

ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title='FloodPlan',layout='wide')
mode=st.sidebar.radio('Workspace',['Planning','Custom grid','Oil tank','Gas tank','Well diagnostics','Line displacement'])
st.sidebar.caption('Volve and synthetic examples • v0.8.0 • research prototype')
if mode=='Planning':
    components.html((ROOT/'FloodPlan.html').read_text(encoding='utf-8'),height=2100,scrolling=True)
    st.stop()
st.title(mode)
if mode=='Custom grid':
    import csv
    from io import StringIO
    from run_case import RockGrid, run
    sample = (ROOT/'samples/rock.csv').read_bytes()
    st.caption('Run one independent 1,080-day plan. Use 315 cells with 1-based row and column, mD and porosity as a fraction.')
    st.download_button('Download grid template',sample,'rock.csv')
    upload = st.file_uploader('Custom grid or leave blank for the reference case',type='csv')
    rate = st.number_input('Total injection, rm³/day',min_value=1.,max_value=10000.,value=300.)
    north = st.number_input('North share, %',min_value=0.,max_value=100.,value=40.)
    try:
        data = upload.getvalue() if upload is not None else sample
        rock = RockGrid.read(StringIO(data.decode('utf-8-sig')))
        history,cells,margin = run(rock,rate,north/100)
        last = history[-1]
        st.metric('Peak cell pressure',f"{last['peak']:.2f} bar")
        st.metric('Recovery at day 1,080',f"{last['rf']:.2%}")
        st.metric('Discounted operating margin',f"USD {margin:,.0f}")
        st.caption('Reference economic assumptions apply. The planning tab remains unchanged.')
        df = pd.DataFrame(history).set_index('day')
        st.line_chart(df[['qo','qw']])
        st.download_button('Save history',df.to_csv().encode(),'history.csv')
        grid = pd.DataFrame(cells)
        st.dataframe(grid)
        st.download_button('Save final grid',grid.to_csv(index=False).encode(),'final_grid.csv')
    except (ValueError, ArithmeticError, csv.Error) as exc:
        st.error(str(exc))
    st.stop()
if mode=='Line displacement':
    pv=st.number_input('Pore volume (reservoir m³)',min_value=1.,value=472500.)
    q=st.number_input('Constant rate (reservoir m³/day)',min_value=.01,value=400.)
    result=welge(pv,q)
    st.metric('Ideal breakthrough in days',round(result['days_bt'],2))
    st.json({k:float(v) for k,v in result.items()})
    st.line_chart(pd.read_csv(ROOT/'results/welge.csv').set_index('sw'))
    st.stop()
sample=ROOT/'samples'/({'Oil tank':'oil','Gas tank':'gas','Well diagnostics':'wells'}[mode]+'.csv')
st.download_button('Download input template',sample.read_bytes(),sample.name)
user=st.file_uploader('Optional CSV with identical column names and units',type='csv')
if user is None:
    st.info('Showing known-answer synthetic data. See README for units.')
try:
    d=pd.read_csv(user if user is not None else sample)
    required=pd.read_csv(sample,nrows=0).columns
    d=d[list(required)].astype(float)
    if len(d)<3 or not np.isfinite(d.to_numpy()).all() or d.day.iloc[0]!=0 or not d.day.is_monotonic_increasing or d.day.duplicated().any():
        raise ValueError('Provide at least three finite rows starting at day 0, with strictly increasing dates.')
    t=d.pop('day').to_numpy()
    if mode=='Oil tank':
        m=st.number_input('Gas-cap ratio',min_value=0.,value=.1)
        sw=st.number_input('Initial water fraction',min_value=0.,max_value=.99,value=.2)
        cf=st.number_input('Rock compressibility per bar',min_value=0.,value=4e-5,format='%.7f')
        cw=st.number_input('Water compressibility per bar',min_value=0.,value=3e-5,format='%.7f')
        method=st.selectbox('Aquifer support',['supplied','schilthuis','hurst','carter_tracy'])
        if method!='supplied':
            c=st.number_input('J, C or B in the units given in README',min_value=0.,value={'schilthuis':.5,'hurst':2.,'carter_tracy':10.}[method])
            ts=st.number_input('Time scale, days',min_value=.001,value=3. if method=='hurst' else 10.)
            d['we']=aquifer(t,d.p,method,c,ts)
        n,data=Tank(sw,cf,cw,m).solve(**d)
        st.metric('Estimated initial oil, standard m³',f'{n:,.1f}')
        df=pd.DataFrame(data,index=t)
        df['we']=d.we.to_numpy()
        st.caption('Havlena–Odeh • observations and through-origin fit')
        st.line_chart(pd.DataFrame({'measured':df.corrected,'fit':df.expansion*n}).set_index(df.expansion))
        st.caption('Drive fractions over time')
        st.line_chart(df[['oil_solution','gas_cap','rock','connate_water','aquifer','injection']])
        st.caption('Campbell • apparent inventory versus cumulative oil')
        st.line_chart(df[['campbell']].set_index(d.np_o.to_numpy()))
    elif mode=='Gas tank':
        df=pd.DataFrame({'gp':d.gp.to_numpy(),'apparent_gas':cole(**d)},index=t)
        st.caption('Cole • apparent gas versus cumulative gas')
        st.line_chart(df.set_index('gp'))
    else:
        v,h,s=hall(t,d.qi,d.bhp,d.pavg)
        w,g=chan(t,d.qo,d.qw)
        df=pd.DataFrame(dict(volume=v,hall=h,slope=s,wor=w,derivative=g),index=t)
        st.caption('Hall • integrated pressure difference versus injected volume')
        st.line_chart(df[['volume','hall']].set_index('volume'))
        st.caption('Chan • log₁₀ of positive WOR and derivative versus log₁₀ of elapsed days')
        log=df.loc[t>0,['wor','derivative']]
        log=np.log10(log.where(log>0))
        log.index=np.log10(log.index)
        st.line_chart(log)
    df.index.name='day'
    st.dataframe(df)
    st.download_button('Save calculated data',df.to_csv().encode(),'diagnostics.csv')
except (ValueError,KeyError,ArithmeticError,pd.errors.ParserError) as exc:
    st.error(str(exc))
