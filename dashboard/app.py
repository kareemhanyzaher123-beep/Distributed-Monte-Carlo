import subprocess
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from runner import compare, probe, ROOT

st.set_page_config(page_title='Monte Carlo Lab', page_icon='π', layout='wide')
st.title('Monte Carlo Lab')
st.caption('SCx61 · Project 6 / Distributed computing with MPI')
st.info('Live calculations run on MPI ranks in four Docker containers sharing one host. A cloud VM is still one physical/virtual host, not four independent machines.')
with st.sidebar:
    st.header('Experiment controls')
    samples = int(st.number_input('Samples', 1, 100_000_000, 10_000_000, step=100_000))
    ranks = st.select_slider('MPI ranks', options=[1,2,3,4,5,6,7,8], value=4)
    seed = int(st.number_input('Random seed', 0, 2**32-1, 42))
    run = st.button('Run serial + MPI', type='primary', use_container_width=True)
    if st.button('Check four nodes', use_container_width=True):
        try:
            st.session_state['nodes'] = probe()
        except (subprocess.SubprocessError, OSError, RuntimeError) as e:
            st.error(f'Node check failed: {e}')
    if 'nodes' in st.session_state:
        st.write('Last successful probe: ' + ', '.join(st.session_state['nodes']))
    st.caption('Each experiment runs serial first, then MPI. Times exclude process startup; one run is not a rigorous benchmark.')
if run:
    st.session_state.pop('experiment', None)
    try:
        with st.spinner('Executing real serial and MPI jobs…'):
            serial, mpi, passed = compare(samples, seed, ranks)
        st.session_state['experiment'] = (samples, seed, ranks, serial, mpi, passed)
    except (subprocess.SubprocessError, OSError, ValueError, RuntimeError, KeyError) as e:
        st.error(f'Execution failed: {e}')
        if isinstance(e, subprocess.CalledProcessError):
            st.code((e.stderr or '')[-3000:])

live, visual, history = st.tabs(['Live experiment', 'Sampling geometry', 'Saved benchmarks'])
with live:
    if 'experiment' not in st.session_state:
        st.write('Choose settings and run an experiment to see measured results.')
    else:
        n, used_seed, k, serial, mpi, passed = st.session_state['experiment']
        st.caption(f'Last completed run: {n:,} samples · seed {used_seed} · {k} ranks')
        speed = serial['seconds']/mpi['seconds'] if mpi['seconds'] > 0 else float('nan')
        a,b,c,d = st.columns(4)
        a.metric('Estimated π', f"{mpi['pi']:.9f}")
        b.metric('Integral of x²', f"{mpi['integral']:.9f}")
        c.metric('Speedup', f'{speed:.2f}×')
        d.metric('Efficiency', f'{100*speed/k:.1f}%')
        (st.success if passed else st.error)('Oracle PASS — sample count, integer hits and integral agree.' if passed else 'Oracle FAIL — results do not match.')
        left,right = st.columns(2)
        with left:
            st.subheader('Measured kernel time')
            st.bar_chart(pd.DataFrame({'seconds':[serial['seconds'],mpi['seconds']]}, index=['Serial','MPI']))
        with right:
            st.subheader('Per-rank calculation time')
            times = mpi.get('rank_seconds', [])
            st.bar_chart(pd.DataFrame({'seconds':times}, index=[f'Rank {i}' for i in range(len(times))]))
        st.subheader('Correctness and placement')
        st.dataframe(pd.DataFrame([{'metric': key, 'serial': serial[key], 'MPI':mpi[key]} for key in ['samples','hits','pi','integral','pi_error','integral_error','seconds']]), hide_index=True, use_container_width=True)
        st.dataframe(pd.DataFrame({'rank':list(range(len(mpi['hosts']))),'node':mpi['hosts'],'kernel_seconds':mpi['rank_seconds']}), hide_index=True, use_container_width=True)
        with st.expander('Raw CLI output'):
            st.json({'serial':serial,'mpi':mpi})
with visual:
    st.subheader('How Monte Carlo estimates π')
    st.caption('Illustrative subset: up to 3,000 points from chunk 0 with the selected seed, not the full experiment.')
    n = min(samples,3000)
    xy = np.random.default_rng(np.random.SeedSequence([seed,0])).random((n,2))
    x,y = xy.T
    inside = x*x+y*y<=1
    f = go.Figure()
    for mask,name,color in [(inside,'Inside','#25c9a0'),(~inside,'Outside','#f5a65b')]:
        f.add_scatter(x=x[mask],y=y[mask],mode='markers',name=name,marker=dict(size=4,color=color,opacity=.7))
    t=np.linspace(0,np.pi/2,200)
    f.add_scatter(x=np.cos(t),y=np.sin(t),mode='lines',name='Quarter circle',line=dict(color='#9da9ba'))
    f.update_layout(height=500, xaxis=dict(range=[0,1],title='x'),yaxis=dict(range=[0,1],scaleanchor='x',title='y'),margin=dict(l=25,r=25,t=20,b=25))
    st.plotly_chart(f,use_container_width=True)
    st.latex(r'\hat{\pi}=4\frac{\mathrm{hits}}{N}\qquad \widehat{I}=\frac{1}{N}\sum_i x_i^2')
with history:
    st.subheader('Recorded benchmark sessions')
    files = sorted((ROOT/'results').glob('benchmark*.csv'))
    if not files:
        st.info('No saved benchmark CSV files found.')
    else:
        path = st.selectbox('Dataset',files,format_func=lambda p:p.name)
        try:
            df=pd.read_csv(path)
            st.dataframe(df,hide_index=True,use_container_width=True)
            if {'samples','mode','processes','speedup'}.issubset(df.columns):
                n=st.selectbox('Sample count',sorted(df['samples'].unique()))
                subset=df[(df['samples']==n)&(df['mode']=='mpi')].sort_values('processes')
                st.line_chart(subset.set_index('processes')['speedup'])
            st.download_button('Download original CSV',path.read_bytes(),file_name=path.name,mime='text/csv')
        except (ValueError,OSError) as e:
            st.error(str(e))
