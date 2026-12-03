"""Spin by OXXO - Customer value & Flip-Out executive dashboard (Streamlit)."""
import base64
import html
import json
import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title='Spin | CLTV & Flip-Out dashboard', page_icon=':credit_card:', layout='wide')
APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(APP_DIR, 'data')
ASSETS = os.path.join(APP_DIR, 'assets')       # logos (copied from Evidence 3/dashboard_inputs/logos)

# Spin by OXXO palette: purple, orange, white, light blue. Text colors come from the Streamlit theme
# (.streamlit/config.toml has a light and a dark theme), so everything below works in both modes.
PURPLE, PURPLE_DARK, ORANGE, LIGHT_BLUE = '#6A2BC4', '#4B1A9E', '#FF7A00', '#5EC4F0'
WHITE, GREY, LAVENDER, VIOLET = '#FFFFFF', '#9A93A8', '#B79CF2', '#8A55E0'
MUTED, GRID = GREY, 'rgba(128,128,128,0.22)'
FONT = dict(family='system-ui, -apple-system, Segoe UI, sans-serif', size=13)
DAYS_PER_MONTH = 30.4375
# Chart labels in black; in dark mode black would be invisible, so they use the theme's light text there.
LABEL_INK = '#ECEAF1' if getattr(st.context.theme, 'type', 'light') == 'dark' else '#000000'

st.markdown(f"""
<style>
/* ---------- page width: use the whole screen ---------- */
[data-testid="stMainBlockContainer"], .block-container {{max-width: 100%; padding: 3.6rem 2.2rem 3rem;}}

/* ---------- viewport-based layout: Overview fills the first window; CLTV charts sized to one window ----------
   --top-fixed = everything above the Overview content that is not the banner:
   page padding (3.6rem) + gap above the banner (1rem) + banner margin (1rem) + tab bar (40px)
   + tab-panel padding (1rem). --toolbar = Streamlit's fixed top bar. */
:root {{--toolbar: 3.75rem; --hdr-h: clamp(190px, 32vh, 340px); --top-fixed: calc(6.6rem + 40px);}}

/* ---------- header ---------- */
.spin-header {{box-sizing: border-box; min-height: var(--hdr-h); display: flex; align-items: center;
  gap: clamp(20px, 2vw, 40px); background: linear-gradient(120deg, {PURPLE_DARK} 0%, {PURPLE} 65%, #8A55E0 100%);
  border-radius: 16px; padding: clamp(16px, 3vh, 34px) clamp(24px, 2.6vw, 48px); margin: 0 0 1rem; color: {WHITE};
  border-bottom: 6px solid {ORANGE};}}
.spin-header .hlogo {{flex: 0 0 auto; align-self: stretch; padding-right: clamp(20px, 2vw, 40px);
  border-right: 1px solid rgba(255,255,255,.35); display: flex; align-items: center;}}
.spin-header .hlogo img {{height: clamp(110px, 20vh, 220px); display: block;
  object-fit: contain !important;}}   /* Streamlit's scale-down would cap the SVG at its native size */
.spin-header .htxt {{flex: 1 1 auto; min-width: 0;}}
.spin-header .title {{font-size: clamp(2.6rem, 6.4vh, 4.4rem); font-weight: 700; line-height: 1.1;
  margin: 0 0 clamp(8px, 1.6vh, 18px);}}
.spin-header .sub {{font-size: clamp(.9rem, 1.9vh, 1.2rem); opacity: .92; line-height: 1.5; max-width: 95ch;}}

/* Screen 1: cards + KPIs fill the rest of the first window (banner and tabs above). */
.st-key-ov_screen1 {{--tile: clamp(72px, 12vh, 130px);      /* closed drop-down; --sp = same space above, between and below */
  --sp: max(14px, calc((100vh - var(--top-fixed) - var(--hdr-h) - var(--tile) - 112px) / 3));
  box-sizing: border-box; min-height: calc(100vh - var(--top-fixed) - var(--hdr-h)); padding: var(--sp) 0;
  margin-bottom: -3rem;   /* cancels the page's bottom padding: Overview fits the window with no scroll */
  justify-content: flex-start; row-gap: 14px;}}
.st-key-ov_screen1 > :last-child {{margin-top: auto;}}             /* a card opens into the space above the KPIs */
.st-key-ov_screen1:has(details[open]) {{padding-bottom: min(var(--sp), 14px);}}
.st-key-ov_screen1 [data-testid="stMarkdownContainer"] {{margin-bottom: 0;}}   /* Streamlit's -1rem would skew the spacing */
.st-key-ov_screen1 .tguide, .st-key-ov_screen1 .kpis {{margin: 0;}}
.st-key-ov_screen1 .tab-card .t {{font-size: clamp(1rem, 2.2vh, 1.4rem); min-height: calc(var(--tile) - 5px);
  padding: 0 clamp(14px, 1.3vw, 24px);}}
.st-key-ov_screen1 .tab-card .d {{font-size: clamp(.86rem, 1.7vh, 1.1rem); line-height: 1.45;
  padding: 0 clamp(14px, 1.3vw, 24px) clamp(12px, 2vh, 22px);}}
@media (max-height: 850px) {{    /* short windows: give the open text the space above the cards, so the KPIs stay in view */
  .st-key-ov_screen1:has(details[open]) {{padding-top: 12px; padding-bottom: 8px; row-gap: 10px;}}
  .st-key-ov_screen1 .tab-card[open] .t {{min-height: 58px;}}
  .st-key-ov_screen1 .tab-card .d {{line-height: 1.4;}}}}

/* Screen 2: both charts + the commission box fit in one window below the toolbar. */
/* chart height = window - toolbar - section titles - commission box (~214px) - 1rem gap - 1.5rem breathing room */
:root {{--s2-title: 2.6rem; --s2-box: 214px; --chart-h: max(250px, calc(100vh - var(--toolbar) - var(--s2-title) - var(--s2-box) - 2.5rem));}}
.st-key-ov_screen2 .sec {{margin: 0; height: var(--s2-title); align-items: center;}}
div.st-key-ov_chart_l.st-key-ov_chart_l, div.st-key-ov_chart_r.st-key-ov_chart_r {{height: var(--chart-h) !important;
  min-height: 250px; flex: 0 0 auto !important;}}
.st-key-ov_chart_l > [data-testid="stElementContainer"], .st-key-ov_chart_r > [data-testid="stElementContainer"] {{
  flex: 1 1 0 !important; min-height: 0; height: 100% !important;}}
.st-key-ov_chart_l [data-testid="stFullScreenFrame"], .st-key-ov_chart_r [data-testid="stFullScreenFrame"],
.st-key-ov_chart_l [data-testid="stPlotlyChart"], .st-key-ov_chart_r [data-testid="stPlotlyChart"] {{height: 100% !important;}}
.st-key-ov_assump .sec {{height: 2rem;}}
.st-key-ov_assump .note {{margin: 0 0 4px;}}
.logo-alt {{font-weight: 800; letter-spacing: .03em;}}

/* ---------- section titles (fixed height so side-by-side blocks line up) ---------- */
.sec {{display: flex; align-items: baseline; gap: 10px; height: 2.1rem; margin: 18px 0 6px; overflow: hidden;}}
.sec .t {{font-size: 1.22rem; font-weight: 700; white-space: nowrap;}}
.sec .n {{font-size: .85rem; opacity: .65; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0;}}
.note {{font-size: .85rem; opacity: .7; margin: -2px 0 10px;}}
.stTabs [data-baseweb="tab"] {{font-weight: 600;}}

/* ---------- tab guide (one grid row = equal heights) ---------- */
.tguide {{display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 14px; margin: 6px 0 14px; align-items: start;}}
.tab-card {{border: 1px solid rgba(128,128,128,0.28); border-radius: 10px; box-sizing: border-box;}}
.tab-card .t {{font-weight: 700; cursor: pointer; list-style: none; display: flex; align-items: center;
  justify-content: space-between; gap: 8px;}}
.tab-card .t::-webkit-details-marker {{display: none;}}
.tab-card .t::after {{content: ''; flex: 0 0 auto; width: 8px; height: 8px; border: solid currentColor; border-width: 0 2px 2px 0;
  opacity: .6; transform: translateY(-2px) rotate(45deg);}}
.tab-card[open] .t::after {{transform: translateY(2px) rotate(225deg);}}
.tab-card .t:focus-visible {{outline: 2px solid {PURPLE}; outline-offset: 2px; border-radius: 8px;}}
.tab-card .d {{font-size: .88rem; opacity: .85;}}

/* ---------- KPI tiles: identical size in every tab (always 5 per row) ---------- */
.kpis {{display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 14px; margin: 12px 0 8px;}}
.kpi {{box-sizing: border-box; height: 112px; background: rgba(106,43,196,0.08); border-left: 4px solid {PURPLE};
  border-radius: 10px; padding: 12px 16px; display: flex; flex-direction: column; justify-content: space-between;
  min-width: 0;}}
.kpi .kl {{font-size: .85rem; opacity: .75; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}}
.kpi .ki {{cursor: help; opacity: .6; margin-left: 4px;}}
.kpi .kv {{font-size: 1.75rem; font-weight: 600; line-height: 1.15; white-space: nowrap; overflow: hidden;
  text-overflow: ellipsis; font-variant-numeric: tabular-nums;}}
.kpi .kd {{font-size: .8rem; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-height: 1.1em;}}
.kpi .kd.up {{color: #16a34a;}} .kpi .kd.down {{color: #dc2626;}} .kpi .kd.flat {{opacity: .6;}}

/* ---------- commission assumptions with merchant logos ---------- */
.brandrow {{display: flex; align-items: center; gap: 10px; height: 52px; margin-bottom: 4px;}}
.chip {{display: inline-flex; align-items: center; justify-content: center; height: 44px; padding: 0 12px;
  background: #FFFFFF; border: 1px solid rgba(128,128,128,0.3); border-radius: 9px; box-sizing: border-box;}}
.chip img {{display: block;}}
.chip .logo-alt {{color: #1F1E24; font-size: .9rem;}}
.brandrow .cap {{flex: 1 1 auto; font-size: .9rem; opacity: .8; line-height: 1.2; min-width: 0;}}
.brandrow .rate {{flex: 0 0 auto; height: 44px; box-sizing: border-box; display: inline-flex; align-items: center;
  padding: 0 14px; background: #FFFFFF; border: 1px solid rgba(128,128,128,0.3); border-radius: 9px;
  font-size: 1.6rem; font-weight: 700; color: #000000; font-variant-numeric: tabular-nums;}}

/* ---------- persona cards (one grid row = equal heights) ---------- */
.pcards {{display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; margin: 6px 0 4px; align-items: stretch;}}
.pcard {{border: 1px solid rgba(128,128,128,0.28); border-radius: 12px; padding: 14px 16px 12px;
  display: flex; flex-direction: column; min-width: 0;}}
.pcard .strip {{height: 6px; border-radius: 3px; margin-bottom: 10px;}}
.pcard .pname {{font-weight: 700; font-size: 1.08rem; line-height: 1.25; height: 2.5em; overflow: hidden;}}
.pcard .pstats {{display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; margin: 6px 0 12px;}}
.pcard .pstats div {{background: rgba(128,128,128,0.09); border-radius: 7px; padding: 6px 8px; min-width: 0;}}
.pcard .pstats b {{display: block; font-size: .98rem; font-variant-numeric: tabular-nums; white-space: nowrap;}}
.pcard .pstats span {{display: block; font-size: .72rem; opacity: .7; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}}
.ptiles {{container-type: inline-size; display: grid; grid-template-columns: 1fr 1fr; gap: 10px;}}
.ptile {{border-radius: 9px; padding: 10px 11px 9px; background: rgba(128,128,128,0.07); min-width: 0;}}
.ptile .ph {{display: flex; align-items: center; gap: 6px; font-size: .76rem; opacity: .78; white-space: nowrap; overflow: hidden;}}
.ptile .ph svg {{flex: 0 0 auto; width: 16px; height: 16px;}}
.ptile .pv {{font-size: 1.3rem; font-size: clamp(1rem, 7.5cqw, 1.5rem); font-weight: 700; line-height: 1.2; margin: 4px 0 6px;
  white-space: nowrap; font-variant-numeric: tabular-nums;}}
.ptile .bar {{height: 7px; border-radius: 4px; background: rgba(128,128,128,0.2); overflow: hidden;}}
.ptile .bar i {{display: block; height: 100%; border-radius: 4px;}}
.ptile .pn {{font-size: .72rem; opacity: .7; margin-top: 5px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}}
.pflip {{display: flex; align-items: center; justify-content: space-between; gap: 8px; margin: 12px 0 10px;
  padding: 8px 11px; border-radius: 9px; border: 1px dashed rgba(128,128,128,0.4); font-size: .82rem;}}
.pflip b {{font-size: 1.1rem; color: {ORANGE};}}
.pdesc {{border-top: 1px solid rgba(128,128,128,0.25); padding-top: 8px;}}
.pdesc summary {{cursor: pointer; font-weight: 600; font-size: .9rem; list-style: none; display: flex;
  align-items: center; justify-content: space-between;}}
.pdesc summary::-webkit-details-marker {{display: none;}}
.pdesc summary::after {{content: '\\25BE'; opacity: .6; transition: transform .15s;}}
.pdesc[open] summary::after {{transform: rotate(180deg);}}
.pdesc p {{font-size: .86rem; opacity: .85; margin: 8px 0 2px; line-height: 1.45;}}
/* ---------- act ---------- */
.actwrap {{overflow-x: auto; margin: 6px 0 12px;}}
.acttab {{width: 100%; min-width: 900px; border-collapse: collapse; font-size: .92rem; table-layout: fixed;}}
.acttab th {{text-align: left; padding: 10px 14px; border: 0; border-bottom: 2px solid {PURPLE}; font-weight: 700;}}
.acttab td {{padding: 12px 14px; border: 0; border-bottom: 1px solid rgba(128,128,128,0.28); vertical-align: top; line-height: 1.4;}}
.acttab th:nth-child(1) {{width: 37%;}} .acttab th:nth-child(2) {{width: 21%;}} .acttab th:nth-child(3) {{width: 21%;}}
.acttab th:nth-child(4) {{width: 8%;}} .acttab th:nth-child(5) {{width: 13%;}}
.acttab td span {{display: block; font-size: .84rem; opacity: .75; margin-top: 3px;}}
.acttab td i {{font-style: normal; font-weight: 700; font-size: .84rem; padding: 4px 11px; border-radius: 999px; white-space: nowrap;
  display: inline-block; border: 1.5px solid transparent;}}
.acttab i.hi {{background: {PURPLE}; color: {WHITE};}} .acttab i.me {{background: {LAVENDER}; color: #1F1E24;}}
.acttab i.lo {{border-color: rgba(128,128,128,.55);}} .acttab i.en {{background: {LIGHT_BLUE}; color: #1F1E24;}}
.acttab i.no {{border: 1.5px dashed rgba(128,128,128,.7);}}
.steps {{display: grid; gap: 0; margin: 12px 0 6px; border: 1px solid rgba(128,128,128,0.28); border-radius: 10px; overflow: hidden;}}
.steps .s {{display: grid; grid-template-columns: 150px minmax(0, 1fr); gap: 16px; padding: 11px 16px;}}
.steps .s + .s {{border-top: 1px solid rgba(128,128,128,0.22);}}
.steps .t {{font-weight: 700;}} .steps .d {{font-size: .92rem; line-height: 1.5;}}
/* ---------- why it happens ---------- */
.whyfig {{overflow-x: auto; margin: 4px 0 8px;}}
.whyfig svg {{display: block; width: 100%; min-width: 960px; max-width: 1560px; height: auto; margin: 0 auto;}}
.whykey {{display: flex; flex-wrap: wrap; gap: 6px 24px; font-size: .88rem; margin: 2px 0 8px; align-items: center;}}
.whykey span {{display: inline-flex; align-items: center; gap: 8px;}}
.whykey i {{display: inline-block; width: 34px;}}
.whykey i.s {{border-top: 3px solid {PURPLE};}} .whykey i.h {{border-top: 2px dashed #8A8398;}}
.whykey i.b {{height: 16px; border: 1.5px dashed currentColor; border-radius: 4px;}}
.whykey b.o {{color: {ORANGE};}}
[class*='st-key-why_part_'] {{min-height: 164px;}}
[class*='st-key-why_part_'] [data-testid="stMarkdownContainer"] {{margin-bottom: 0;}}
.wpart .t {{font-weight: 700; margin-bottom: 4px;}} .wpart .d {{font-size: .88rem; opacity: .85; line-height: 1.45;}}
/* ---------- previous / final model cards ---------- */
.dcards {{display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin: 4px 0 6px;}}
.dcard {{border: 1px solid rgba(128,128,128,0.28); border-radius: 10px; padding: 10px 16px;}}
.dcard .dk {{font-size: .74rem; text-transform: uppercase; letter-spacing: .04em; opacity: .6;}}
.dcard .dv {{font-weight: 700; font-size: 1.05rem; margin: 2px 0;}}
.dcard .dn {{font-size: .85rem; opacity: .8;}}

/* ---------- experiment timeline ---------- */
.xline {{display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; margin: 6px 0 6px; position: relative;}}
.xcard {{border: 1px solid rgba(128,128,128,0.28); border-radius: 10px; padding: 12px 14px; display: flex;
  flex-direction: column; gap: 6px; min-width: 0;}}
.xtop {{display: flex; align-items: center; gap: 8px;}}
.xn {{width: 24px; height: 24px; border-radius: 50%; background: {PURPLE}; color: {WHITE}; font-weight: 700;
  font-size: .8rem; display: inline-flex; align-items: center; justify-content: center;}}
.xd {{font-size: .8rem; opacity: .65; font-variant-numeric: tabular-nums;}}
.xt {{font-weight: 700; font-size: 1rem; line-height: 1.3;}}
.xr {{font-size: .86rem; opacity: .85; line-height: 1.4; flex: 1 1 auto;}}
.xb {{align-self: flex-start; font-size: .8rem; font-weight: 700; padding: 3px 10px; border-radius: 999px;}}
.xb.rej {{background: rgba(220,38,38,.12); color: #b91c1c;}}
.xb.neu {{background: rgba(128,128,128,.16);}}
.xb.ok {{background: rgba(22,163,74,.13); color: #15803d;}}
.xb.fin {{background: {PURPLE}; color: {WHITE};}}
.xdet {{border-top: 1px solid rgba(128,128,128,0.25); padding-top: 6px; font-size: .82rem;}}
.xdet summary {{cursor: pointer; font-weight: 600; opacity: .8;}}
.xdet ul {{margin: 6px 0 4px; padding-left: 1.1rem; opacity: .85;}}
.xrun {{opacity: .6; font-size: .76rem; word-break: break-word;}}
@media (max-width: 1100px) {{.xline {{grid-template-columns: repeat(2, minmax(0, 1fr));}} .dcards {{grid-template-columns: 1fr;}}}}

@media (max-width: 1100px) {{.kpis {{grid-template-columns: repeat(3, minmax(0, 1fr));}}
  .pcards, .tguide {{grid-template-columns: repeat(2, minmax(0, 1fr));}}}}
</style>""", unsafe_allow_html=True)


@st.cache_data
def load():
    personas = pd.read_csv(os.path.join(DATA, 'personas.csv'))
    targets = pd.read_csv(os.path.join(DATA, 'target_list.csv'))
    by_persona = pd.read_csv(os.path.join(DATA, 'model_by_persona.csv'))
    drivers = pd.read_csv(os.path.join(DATA, 'drivers.csv'))
    with open(os.path.join(DATA, 'model_card.json')) as f:
        card = json.load(f)
    with open(os.path.join(DATA, 'kpis.json')) as f:
        kpis = json.load(f)
    with open(os.path.join(DATA, 'v2_results.json')) as f:     # model experiments, exported from Databricks
        v2 = json.load(f)
    # final (frozen) XGBoost, used only by the Model tab; the other tabs keep the previous model's files above
    xgb_scores = pd.read_csv(os.path.join(DATA, 'model_xgb_scores.csv'))
    xgb_drivers = pd.read_csv(os.path.join(DATA, 'drivers_xgb.csv'))
    return personas, targets, by_persona, drivers, card, kpis, v2, xgb_scores, xgb_drivers


@st.cache_data
def logo_uri(fname):
    path = os.path.join(ASSETS, fname)
    if not os.path.exists(path):
        return None
    mime = 'image/svg+xml' if fname.endswith('.svg') else 'image/png'
    with open(path, 'rb') as f:
        return f'data:{mime};base64,' + base64.b64encode(f.read()).decode()


def logo(fname, alt, height=None):
    """<img> of a logo in assets/ (falls back to the brand name if the file is missing)."""
    uri = logo_uri(fname)
    if uri is None:
        return f"<span class='logo-alt'>{alt}</span>"
    size = f" style='height:{height}px'" if height else ''
    return f"<img src='{uri}' alt='{alt}' title='{alt}'{size}>"


personas, targets, by_persona, drivers, card, kpis, v2, xgb_scores, xgb_drivers = load()
# Target list: rank users with the final (frozen) XGBoost; deciles recomputed on its ranking (1 = top 10% of scores)
targets = targets.drop(columns=['flipout_score', 'rank', 'score_decile']).merge(xgb_scores, on='userId', validate='1:1')
targets['score_decile'] = (targets['rank'] - 1) * 10 // len(targets) + 1
links = pd.read_csv(os.path.join(DATA, 'system_links.csv'))              # "Why it happens": tested links of the system
sys_personas = pd.read_csv(os.path.join(DATA, 'system_personas.csv'))
actions = pd.read_csv(os.path.join(DATA, 'actions.csv'))                 # "Act": reach, spend and assumptions per action
with open(os.path.join(DATA, 'pilot.json')) as f:
    pilot = json.load(f)
n_sup = int((links['status'] == 'Supported').sum())
COLOR = dict(zip(personas['name'], personas['color']))
ORDER = list(personas['name'])

# ------------------------------------------------------------------ commission assumptions (sliders in Personas)
BASE_OXXO, BASE_OUT = round(kpis['c_oxxo'] * 100, 2), round(kpis['c_out'] * 100, 2)   # 0.5% / 1.0%
c_oxxo = st.session_state.get('c_oxxo_pct', BASE_OXXO) / 100
c_out = st.session_state.get('c_out_pct', BASE_OUT) / 100


def blended(oxxo_share):
    return oxxo_share * c_oxxo + (1 - oxxo_share) * c_out


# CLTV = avg monthly spend x blended commission x lifespan (months), recomputed with the slider commissions
personas['cltv_per_user'] = personas['avg_monthly_spend'] * blended(personas['oxxo_spend_share']) * personas['lifespan_months']
personas['revenue_2025'] = (personas['oxxo_spend_2025'] * c_oxxo
                            + (personas['spend_2025'] - personas['oxxo_spend_2025']) * c_out)
personas['pct_revenue'] = personas['revenue_2025'] / personas['revenue_2025'].sum()
personas['total_cltv'] = personas['cltv_per_user'] * personas['users']
personas['pct_total_cltv'] = personas['total_cltv'] / personas['total_cltv'].sum()
targets['cltv_mxn'] = (targets['avg_monthly_spend'] * blended(targets['oxxo_spend_share'])
                       * targets['account_age_days'] / DAYS_PER_MONTH)
lifespan_all = kpis.get('lifespan_months', kpis['account_age_days'] / DAYS_PER_MONTH)
cltv_user = kpis['avg_monthly_spend'] * blended(kpis['oxxo_spend_share']) * lifespan_all


def style(fig, height=360, legend=True):
    fig.update_layout(height=height, font=FONT, margin=dict(l=10, r=10, t=40, b=10),
                      paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', showlegend=legend,
                      legend=dict(orientation='h', yanchor='bottom', y=1.02, x=0, title=None, traceorder='normal'),
                      hoverlabel=dict(font=FONT))
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=GRID)
    return fig


def money(x, d=0):
    return f'${x:,.{d}f}'


def signed_money(x):
    return f"{'+' if x >= 0 else '-'}${abs(x):,.0f}"


def h(text):
    """Escape text for HTML blocks; '$' as an entity so Streamlit never reads it as LaTeX."""
    return html.escape(str(text), quote=True).replace('$', '&#36;')


def section(title, note=''):
    """Section title with a fixed height, so blocks placed side by side start at the same line."""
    n = f"<span class='n'>{h(note)}</span>" if note else ''
    st.markdown(f"<div class='sec'><span class='t'>{h(title)}</span>{n}</div>", unsafe_allow_html=True)


def kpi(label, value, delta=None, sign=0, help=None):
    return dict(label=label, value=value, delta=delta, sign=sign, help=help)


def kpi_row(items):
    """Row of KPI tiles. Always a 5-column grid, so every tile has the same size in every tab."""
    tiles = []
    for k in items:
        tip = f"<span class='ki' title='{h(k['help'])}'>&#9432;</span>" if k['help'] else ''
        if k['delta']:
            cls, arrow = {1: ('up', '&#9650; '), -1: ('down', '&#9660; ')}.get(k['sign'], ('flat', ''))
            delta = f"<div class='kd {cls}'>{arrow}{h(k['delta'])}</div>"
        else:
            delta = "<div class='kd'></div>"
        tiles.append(f"<div class='kpi'><div class='kl'>{h(k['label'])}{tip}</div>"
                     f"<div class='kv'>{h(k['value'])}</div>{delta}</div>")
    st.markdown(f"<div class='kpis'>{''.join(tiles)}</div>", unsafe_allow_html=True)


def sgn(x, tol=1e-9):
    return 1 if x > tol else -1 if x < -tol else 0


# ------------------------------------------------------------------ header
st.markdown(
    f"<div class='spin-header'><div class='hlogo'>{logo('spin_logo.svg', 'Spin by OXXO')}</div>"
    f"<div class='htxt'><div class='title'>Customer Value &amp; Flip-Out Dashboard</div>"
    f"<div class='sub'>{kpis['users']:,} users, monthly data Jan 2025 - Jul 2026. Personas built on 2025 behaviour; "
    f"Flip-Out scores as of 31-May-2026 ({kpis['eligible_users']:,} eligible users). CLTV = avg monthly spend x blended "
    f"commission ({c_oxxo:.2%} OXXO / {c_out:.2%} outside, adjustable in Personas) x lifespan in months."
    f"</div></div></div>",
    unsafe_allow_html=True)

# key + on_change: the buttons in "Why it happens" can open the other tabs
tab_over, tab_pers, tab_target, tab_model, tab_why, tab_act = st.tabs(
    ['Overview', 'Personas', 'Target list', 'Model', 'Why it happens', 'Act'], key='main_tab', on_change='rerun')

# ------------------------------------------------------------------ OVERVIEW
with tab_over:
    TAB_GUIDE = [
        ('Overview', PURPLE, 'Five headline KPIs for the whole user base and a short guide to every tab.'),
        ('Personas', ORANGE, 'One card per persona, a radar, heatmap or side-by-side comparison, then users, revenue and '
                             'CLTV by persona, the commission sliders that recompute CLTV in every tab, and key insights.'),
        ('Target list', LIGHT_BLUE, 'Users ranked by Flip-Out score. Filter by persona and score decile, set the campaign '
                                    'capacity and see the flip-outs captured by the model vs. random selection; '
                                    'download the contact list.'),
        ('Model', PURPLE_DARK, 'Final Flip-Out model and its out-of-time test, comparison with the previous model, the three '
                               'transitions it scores, how it was chosen, top drivers and flip-outs captured by persona.'),
        ('Why it happens', LAVENDER, 'Diagram of the OXXO dependency system (funding, declines, merchants, payroll, channel '
                                     'and card mix): which links our data supports and which are hypotheses.'),
        ('Act', VIOLET, 'What to do first: actions ranked by impact, evidence and effort, and a pilot with a control group '
                        'to prove that the first one works.'),
    ]
    # Screen 1 (first window, with the banner and tab bar above): tab guide + KPIs
    with st.container(key='ov_screen1'):
        st.markdown("<div class='tguide'>" + ''.join(
            f"<details class='tab-card' style='border-top:4px solid {color}'><summary class='t'>{name}</summary>"
            f"<div class='d'>{h(desc)}</div></details>" for name, color, desc in TAB_GUIDE) + "</div>", unsafe_allow_html=True)

        changed = abs(cltv_user - kpis['cltv_per_user']) > 0.005
        d_cltv = cltv_user - kpis['cltv_per_user']
        kpi_row([
            kpi('Users', f"{kpis['users']:,}", help='Unique users in the dataset'),
            kpi('OXXO spend share', f"{kpis['oxxo_spend_share']:.1%}",
                help='Share of 2025 spend made at OXXO (estimated as OXXO share of transactions x spend)'),
            kpi('Flip-Out rate', f"{kpis['flipout_rate']:.1%}",
                help='Share of eligible users that moved >= 10 pp of their spend outside OXXO in Jun-Jul 2026'),
            kpi('Avg monthly spend', money(kpis['avg_monthly_spend']), help='Average 2025 monthly spend per user (MXN)'),
            kpi('CLTV per user', money(cltv_user),
                f"{signed_money(d_cltv)} vs {BASE_OXXO:.1f}% / {BASE_OUT:.1f}%" if changed else None, sgn(d_cltv),
                help=f"Commission {c_oxxo:.2%} OXXO / {c_out:.2%} outside; average account age "
                     f"{kpis['account_age_days']:,.0f} days used as lifespan"),
        ])

# ------------------------------------------------------------------ PERSONAS
ICON = {   # 24x24 line icons, drawn with the text color
    'cltv': "<circle cx='12' cy='12' r='9'/><path d='M15 9.2c-.5-.9-1.6-1.4-3-1.4-1.7 0-3 .8-3 2s1.3 1.7 3 2 3 .8 3 2-1.3 2-3 2"
            "c-1.4 0-2.5-.5-3-1.4M12 6v12'/>",
    'spend': "<path d='M3 4h2l2.4 10.2a1 1 0 0 0 1 .8h8.8a1 1 0 0 0 1-.8L20 8H6.2'/><circle cx='9' cy='19' r='1.4'/>"
             "<circle cx='17' cy='19' r='1.4'/>",
    'oxxo': "<path d='M4 10v10h16V10M3 10l2-6h14l2 6zM10 20v-5h4v5'/>",
    'age': "<rect x='4' y='5' width='16' height='15' rx='2'/><path d='M4 10h16M8 3v4M16 3v4'/>",
}


def icon(name):
    return (f"<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.8' stroke-linecap='round' "
            f"stroke-linejoin='round'>{ICON[name]}</svg>")


def persona_card(p):
    color = p['color']
    tiles = [   # (icon, label, value, bar fill 0-1, note)
        ('cltv', 'CLTV / user', money(p['cltv_per_user']), p['cltv_per_user'] / personas['cltv_per_user'].max(),
         f"{p['cltv_per_user'] / cltv_user:.1f}x the average user"),
        ('spend', 'Monthly spend', money(p['avg_monthly_spend']),
         p['avg_monthly_spend'] / personas['avg_monthly_spend'].max(),
         f"{p['avg_monthly_spend'] / kpis['avg_monthly_spend']:.1f}x the average user"),
        ('oxxo', 'OXXO share', f"{p['oxxo_spend_share']:.1%}", p['oxxo_spend_share'],
         f"average user {kpis['oxxo_spend_share']:.1%}"),
        ('age', 'Account age', f"{p['account_age_days']:,.0f} d", p['account_age_days'] / personas['account_age_days'].max(),
         f"about {p['account_age_days'] / DAYS_PER_MONTH:.0f} months"),
    ]
    tiles_html = ''.join(
        f"<div class='ptile'><div class='ph'>{icon(ic)}<span>{lab}</span></div><div class='pv'>{h(val)}</div>"
        f"<div class='bar'><i style='width:{max(min(fill, 1), 0.02) * 100:.1f}%;background:{color}'></i></div>"
        f"<div class='pn'>{h(note)}</div></div>" for ic, lab, val, fill, note in tiles)
    stats = [(f"{int(p['users']):,}", 'users'), (f"{p['pct_users']:.1%}", 'of base'), (f"{p['pct_revenue']:.1%}", 'of revenue')]
    return (f"<div class='pcard'><div class='strip' style='background:{color}'></div>"
            f"<div class='pname'>{h(p['name'])}</div>"
            f"<div class='pstats'>{''.join(f'<div><b>{v}</b><span>{l}</span></div>' for v, l in stats)}</div>"
            f"<div class='ptiles'>{tiles_html}</div>"
            f"<div class='pflip'><span>Flip-Out rate<br><span style='opacity:.7'>of {int(p['eligible_users']):,} "
            f"eligible users</span></span><b>{p['flipout_rate']:.0%}</b></div>"
            f"<details class='pdesc'><summary>Profile</summary><p>{h(p['profile'])}</p></details></div>")


with tab_pers:
    section('Persona cards', 'click "Profile" on a card to read its description')
    st.markdown("<div class='pcards'>" + ''.join(persona_card(p) for _, p in personas.iterrows()) + "</div>",
                unsafe_allow_html=True)
    st.caption('Bars: CLTV, monthly spend and account age are scaled to the highest persona; '
               'OXXO share is shown on a 0-100% scale.')

    section('Compare personas')
    METRICS = {'cltv_per_user': ('CLTV per user', lambda v: money(v)),
               'avg_monthly_spend': ('Avg monthly spend', lambda v: money(v)),
               'oxxo_spend_share': ('OXXO spend share', lambda v: f'{v:.1%}'),
               'account_age_days': ('Account age (days)', lambda v: f'{v:,.0f}'),
               'tx_per_month': ('Purchases / month', lambda v: f'{v:.1f}'),
               'active_months_pct': ('Active months', lambda v: f'{v:.0%}'),
               'decline_rate': ('Decline rate', lambda v: f'{v:.0%}'),
               'ecommerce_ratio': ('E-commerce share', lambda v: f'{v:.0%}'),
               'app_onboarded': ('Onboarded in app', lambda v: f'{v:.0%}'),
               'flipout_rate': ('Flip-Out rate', lambda v: f'{v:.0%}')}
    view = st.radio('View', ['Radar', 'Heatmap', 'Side by side'], horizontal=True, label_visibility='collapsed', key='compare_view')
    chosen = st.multiselect('Personas to compare', ORDER, default=ORDER)
    sub = personas[personas['name'].isin(chosen)]
    if sub.empty:
        st.warning('Select at least one persona.')
    elif view == 'Radar':
        keys = list(METRICS)
        scale = personas[keys].max()                       # 1 = best persona on that metric

        def luminance(hex_color):
            r, g, b = (int(hex_color.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4))
            return 0.2126 * r + 0.7152 * g + 0.0722 * b

        def rgba(hex_color, alpha):
            r, g, b = (int(hex_color.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4))
            return f'rgba({r},{g},{b},{alpha})'

        theta = [METRICS[k][0] for k in keys]
        fig = go.Figure()
        # Darkest persona first = drawn at the back; lighter shapes on top stay visible.
        for _, p in sub.assign(lum=sub['color'].map(luminance)).sort_values('lum').iterrows():
            r = (p[keys] / scale).tolist()
            fig.add_scatterpolar(r=r + r[:1], theta=theta + theta[:1], name=p['name'], fill='toself',
                                 line=dict(color=p['color'], width=2.5), fillcolor=rgba(p['color'], 0.22),
                                 marker=dict(size=6, color=p['color']), mode='lines+markers',
                                 legendrank=ORDER.index(p['name']),
                                 customdata=[METRICS[k][1](p[k]) for k in keys] + [METRICS[keys[0]][1](p[keys[0]])],
                                 hovertemplate=f"<b>{p['name']}</b><br>%{{theta}}: %{{customdata}}<extra></extra>")
        fig.update_layout(polar=dict(bgcolor='rgba(0,0,0,0)', domain=dict(x=[0, 0.78], y=[0, 1]),
                                     radialaxis=dict(range=[0, 1], showticklabels=False, showline=False, ticks='', gridcolor=GRID),
                                     angularaxis=dict(gridcolor=GRID, linecolor=GRID, rotation=90, direction='clockwise',
                                                      tickfont=dict(size=12, color=LABEL_INK))))
        style(fig, 560)
        fig.update_layout(margin=dict(l=90, r=20, t=50, b=50),
                          legend=dict(orientation='v', x=0.82, xanchor='left', y=0.5, yanchor='middle',
                                      title=dict(text='Persona'), itemclick='toggle', itemdoubleclick='toggleothers'))
        st.plotly_chart(fig, width='stretch')
        st.caption('Each axis is scaled to the persona with the highest value (= outer ring). Hover for the real values.')
    elif view == 'Heatmap':
        keys = list(METRICS)
        z = (sub[keys] - personas[keys].mean()) / personas[keys].std()
        txt = [[METRICS[k][1](v) for k, v in zip(keys, row)] for row in sub[keys].values]
        fig = go.Figure(go.Heatmap(z=z.values, x=[METRICS[k][0] for k in keys], y=sub['name'], text=txt,
                                   texttemplate='%{text}', textfont=dict(color='#000000'),   # cell values: always black
                                   # RdBu without its darkest ends, so the black values stay readable in every cell
                                   colorscale=[[0, '#4393C3'], [0.25, '#92C5DE'], [0.5, '#F7F7F7'], [0.75, '#F4A582'],
                                               [1, '#D6604D']], zmid=0, zmin=-1.6, zmax=1.6, colorbar=dict(title='vs. avg<br>persona (z)'),
                                   hovertemplate='<b>%{y}</b><br>%{x}: %{text}<extra></extra>'))
        fig.update_yaxes(autorange='reversed', tickfont=dict(color=LABEL_INK))
        fig.update_xaxes(tickfont=dict(color=LABEL_INK))
        st.plotly_chart(style(fig, 120 + 70 * len(sub), legend=False), width='stretch')
        st.caption('Color = how far each persona is from the average persona (red above, blue below). Text = real value.')
    else:
        table = sub.set_index('name')[list(METRICS)].T
        table = table.apply(lambda col: [METRICS[k][1](v) for k, v in zip(table.index, col)])
        table.index = [METRICS[k][0] for k in METRICS]
        st.dataframe(table, width='stretch')

    # ---------- CLTV: users / revenue / CLTV by persona, commission sliders and key insights (moved from Overview)
    with st.container(key='ov_screen2'):
        left, right = st.columns([3, 2], gap='large')
        with left:
            section('Users by persona vs. where the value is')
            rows = {'Users': 'pct_users', 'Revenue 2025': 'pct_revenue', 'Total CLTV': 'pct_total_cltv'}
            fig = go.Figure()
            for _, p in personas.iterrows():
                fig.add_bar(y=list(rows), x=[p[v] for v in rows.values()], name=p['name'], orientation='h',
                            marker=dict(color=p['color'], line=dict(width=0)),
                            text=[f"{p[v]:.0%}" if p[v] >= 0.05 else '' for v in rows.values()],
                            textposition='inside', insidetextanchor='middle',
                            customdata=[[int(p['users'])]] * 3,
                            hovertemplate=f"<b>{p['name']}</b><br>%{{y}}: %{{x:.1%}}<br>Users: %{{customdata[0]:,}}<extra></extra>")
            fig.update_layout(barmode='stack', bargap=0.35, xaxis=dict(tickformat='.0%', range=[0, 1]), yaxis=dict(autorange='reversed'))
            with st.container(key='ov_chart_l'):
                st.plotly_chart(style(fig, None), width='stretch', height='stretch')
        with right:
            section('CLTV per user by persona', 'MXN')
            p = personas.sort_values('cltv_per_user')
            fig = go.Figure(go.Bar(x=p['cltv_per_user'], y=p['name'], orientation='h', marker_color=list(p['color']),
                                   text=[money(v) for v in p['cltv_per_user']], textposition='outside', cliponaxis=False,
                                   hovertemplate='<b>%{y}</b><br>CLTV per user: $%{x:,.0f}<extra></extra>'))
            fig.update_xaxes(range=[0, p['cltv_per_user'].max() * 1.4], tickprefix='$')
            with st.container(key='ov_chart_r'):
                st.plotly_chart(style(fig, None, legend=False), width='stretch', height='stretch')

        with st.container(border=True, key='ov_assump'):
            section('CLTV commission assumptions')
            st.markdown("<div class='note'>Team assumption; Spin does not publish its rates. "
                        "The sliders update CLTV and revenue in every tab.</div>", unsafe_allow_html=True)
            s1, s2 = st.columns(2, gap='large')
            with s1:
                st.markdown(f"<div class='brandrow'><span class='chip'>{logo('oxxo.svg', 'OXXO', 30)}</span>"
                            f"<span class='cap'>Spend at OXXO</span>"
                            f"<span class='rate'>{c_oxxo * 100:.2f}%</span></div>", unsafe_allow_html=True)
                st.slider('Commission on OXXO spend', 0.25, 2.0, BASE_OXXO, step=0.05, format='%.2f%%', key='c_oxxo_pct')
            with s2:
                chips = ''.join(f"<span class='chip'>{logo(f, alt, ht)}</span>" for f, alt, ht in
                                [('walmart.svg', 'Walmart', 22), ('heb.png', 'H-E-B', 28), ('soriana.svg', 'Soriana', 26)])
                st.markdown(f"<div class='brandrow'>{chips}<span class='cap'>Spend outside OXXO</span>"
                            f"<span class='rate'>{c_out * 100:.2f}%</span></div>", unsafe_allow_html=True)
                st.slider('Commission on spend outside OXXO', 0.25, 2.0, BASE_OUT, step=0.05, format='%.2f%%', key='c_out_pct')

    pw = personas.set_index('name')
    top = pw['pct_revenue'].idxmax()
    oxxo = pw['oxxo_spend_share'].idxmax()
    pool = by_persona.sort_values('pct_in_top10', ascending=False).iloc[0]
    section('Key insights')
    st.markdown(
        f"- **{top}** is {pw.loc[top, 'pct_users']:.0%} of users but **{pw.loc[top, 'pct_revenue']:.0%} of 2025 revenue**; "
        f"its CLTV ({money(pw.loc[top, 'cltv_per_user'])}) is {pw.loc[top, 'cltv_per_user'] / cltv_user:.1f}x the average. Retaining it is priority #1.\n"
        f"- **{oxxo}** spends **{pw.loc[oxxo, 'oxxo_spend_share']:.0%} at OXXO**, where Spin earns {c_oxxo:.2%} vs. "
        f"{c_out:.2%} outside: each peso moved outside OXXO earns {c_out / c_oxxo:.1f}x the commission.\n"
        f"- **{pool['persona']}** concentrates the model's targets: {pool['pct_in_top10']:.0%} of its eligible users are in "
        f"the top 10% of Flip-Out scores (flip-out rate {pool['flipout_rate']:.0%}).\n"
        f"- Account age is similar across personas (~{kpis['account_age_days'] / DAYS_PER_MONTH:.0f} months), so CLTV differences "
        f"come from **spend level and OXXO share**, not tenure.")


# ------------------------------------------------------------------ WHY IT HAPPENS (systemic view)
# Arrows, signs and "supported / hypothesis" come from data/system_links.csv (notebook section 5); only the drawing is here.
WHY = {   # part of the system: (title, what the data has, x, y, measured?)
    'payroll': ('Payroll cycles', 'no field in the data', 20, 30, False),
    'spei': ('SPEI', '1 - Cash-In share', 300, 30, True),
    'topup': ('Top-ups', 'months with any funding', 20, 170, True),
    'balance': ('Available balance', 'no field in the data', 20, 320, False),
    'cash': ('Cash-In', 'share of funding in cash', 20, 470, True),
    'decl': ('Payment declines', 'decline rate', 300, 240, True),
    'div': ('Merchants', 'merchant diversity', 600, 30, True),
    'tx': ('Purchase frequency', 'purchases per month', 880, 130, True),
    'ecom': ('Channel mix', 'e-commerce share', 600, 345, True),
    'card': ('Card mix', 'account level only', 880, 440, True),
    'oxxo': ('OXXO dependency', 'OXXO share of purchases', 300, 574, True),
    'flip': ('Flip-Out', 'spend moves', 1150, 30, True),
}
WHY_EDGES = {   # arrow: (points, position of its label)
    ('payroll', 'spei'): ([(200, 63), (300, 63)], (245, 63)),
    ('payroll', 'topup'): ([(110, 96), (110, 170)], (110, 130)),
    ('topup', 'balance'): ([(110, 236), (110, 320)], (110, 275)),
    ('balance', 'decl'): ([(200, 353), (250, 353), (250, 290), (300, 290)], (250, 326)),
    ('decl', 'topup'): ([(300, 256), (250, 256), (250, 203), (200, 203)], (250, 228)),
    ('cash', 'oxxo'): ([(200, 503), (340, 503), (340, 574)], (270, 503)),
    ('oxxo', 'cash'): ([(300, 607), (110, 607), (110, 536)], (200, 607)),
    ('spei', 'div'): ([(480, 50), (600, 50)], (540, 50)),
    ('decl', 'div'): ([(480, 250), (530, 250), (530, 80), (600, 80)], (530, 165)),
    ('decl', 'tx'): ([(480, 264), (565, 264), (565, 180), (880, 180)], (700, 180)),
    ('decl', 'oxxo'): ([(400, 306), (400, 574)], (400, 480)),
    ('tx', 'div'): ([(880, 150), (862, 150), (862, 68), (780, 68)], (815, 68)),
    ('div', 'oxxo'): ([(620, 96), (620, 125), (585, 125), (585, 574)], (585, 470)),
    ('ecom', 'decl'): ([(600, 378), (450, 378), (450, 306)], (520, 378)),
    ('ecom', 'oxxo'): ([(690, 411), (690, 574)], (690, 500)),
    ('card', 'div'): ([(880, 460), (845, 460), (845, 88), (780, 88)], (845, 325)),
    ('card', 'ecom'): ([(880, 485), (815, 485), (815, 395), (780, 395)], (815, 440)),
    ('tx', 'flip'): ([(1060, 163), (1150, 163)], (1103, 163)),
    ('div', 'flip'): ([(780, 46), (1150, 46)], (1010, 46)),
    ('decl', 'flip'): ([(480, 284), (1150, 284)], (1010, 284)),
    ('ecom', 'flip'): ([(780, 365), (1150, 365)], (1010, 365)),
    ('oxxo', 'flip'): ([(1060, 607), (1150, 607)], (1103, 607)),
}
WHY_BOX = {'oxxo': (760, 66), 'flip': (110, 610)}          # default node size 180 x 66
DRIVER_OF = {'tx': 'tx_count', 'div': 'merchant_entropy', 'ecom': 'ecommerce_ratio', 'decl': 'decline_rate', 'oxxo': 'oxxo_share'}
WHY_TAG = {'spei': 'chart on this page', 'topup': 'chart on this page', 'cash': 'chart on this page', 'card': 'not in any view or driver',
           'payroll': 'not in any view or driver', 'balance': 'not in any view or driver', 'flip': 'Target list'}
WHY_REASON = {'not measured': 'Not measured in our data', 'no change over time': 'Level never changes: not testable',
              'tested, not confirmed': 'Tested, not confirmed', 'data points the other way': 'Tested; the data points the other way',
              'sign flips for OXXO-heavy users': 'Tested; the sign flips for OXXO-heavy users', 'as expected': 'Sign as expected',
              'opposite of expected': 'Sign is the opposite of what we expected'}
driver_rank = {f: i for i, f in enumerate(xgb_drivers.sort_values('mean_abs_shap', ascending=False)['feature'], 1)}   # final XGBoost


def minus(sign):
    return '+' if sign == '+' else '−'


def why_svg():
    dark = LABEL_INK != '#000000'
    solid, dash, page = ('#A986F5', '#A79FB8', '#14121A') if dark else (PURPLE, '#6F687D', '#FFFFFF')
    out = [f"<svg viewBox='0 0 1270 660' role='img' aria-label='Causal diagram of OXXO dependency: {n_sup} of {len(links)} "
           f"arrows are supported by the data, the rest are hypotheses'><defs>"]
    for name, color in (('S', solid), ('H', dash)):
        out.append(f"<marker id='why{name}' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='11' markerHeight='11' "
                   f"markerUnits='userSpaceOnUse' orient='auto'><path d='M0 0L10 5L0 10z' fill='{color}'/></marker>")
    out.append('</defs>')
    order = links.sort_values('status')                                  # hypotheses first, supported arrows on top
    for _, r in order.iterrows():
        pts, _ = WHY_EDGES[(r['src'], r['dst'])]
        s = r['status'] == 'Supported'
        path = 'M' + 'L'.join(f'{x} {y}' for x, y in pts)
        out.append(f"<path d='{path}' fill='none' stroke='{solid if s else dash}' stroke-width='{3 if s else 1.6}' "
                   f"stroke-dasharray='{'none' if s else '6 5'}' marker-end='url(#why{'S' if s else 'H'})'/>")
    for k, (title, sub, x, y, measured) in WHY.items():
        bw, bh = WHY_BOX.get(k, (180, 66))
        stroke = ORANGE if k in ('oxxo', 'flip') else 'currentColor'
        tag = f"Model driver #{driver_rank[DRIVER_OF[k]]}" if k in DRIVER_OF else WHY_TAG[k]
        out.append(f"<rect x='{x}' y='{y}' width='{bw}' height='{bh}' rx='9' fill='{page}' stroke='{stroke}' "
                   f"stroke-width='{2.2 if k in ('oxxo', 'flip') else 1.3}' stroke-dasharray='{'none' if measured else '4 4'}'/>")
        cx, top = x + bw / 2, y + bh / 2 - 13
        lines = ([(title, 15, 700, 1), ('spend moves', 11.5, 400, .85), ('outside OXXO', 11.5, 400, .85), ('Target list', 11.5, 600, .85)]
                 if k == 'flip' else [(title, 14.5, 700, 1), (sub, 11.5, 400, .85), (tag, 11.5, 600, .85)])
        for i, (txt, size, weight, op) in enumerate(lines):
            out.append(f"<text x='{cx}' y='{top + i * 18}' text-anchor='middle' font-size='{size}' font-weight='{weight}' "
                       f"fill='currentColor' opacity='{op}'>{h(txt)}</text>")
    for _, r in order.iterrows():
        (lx, ly), s = WHY_EDGES[(r['src'], r['dst'])][1], r['status'] == 'Supported'
        out.append(f"<rect x='{lx - 23}' y='{ly - 11}' width='46' height='22' rx='11' fill='{solid if s else page}' "
                   f"stroke='{solid if s else dash}' stroke-width='1.3'/>"
                   f"<text x='{lx - 10}' y='{ly + 6}' text-anchor='middle' font-size='17' font-weight='700' "
                   f"fill='{page if s else 'currentColor'}'>{minus(r['sign'])}</text>"
                   f"<text x='{lx + 8}' y='{ly + 4}' text-anchor='middle' font-size='11.5' font-weight='600' "
                   f"fill='{page if s else 'currentColor'}'>{r['id']}</text>")
    for lx, ly, t in ((166, 278, 'R1'), (236, 556, 'R2')):
        out.append(f"<text x='{lx}' y='{ly + 5}' text-anchor='middle' font-size='14' font-weight='700' fill='{ORANGE}'>{t}</text>")
    return ''.join(out) + '</svg>'


def go_to(tab, view=None):
    st.session_state['main_tab'] = tab
    if view:
        st.session_state['compare_view'] = view


with tab_why:
    L = {(r['src'], r['dst']): r for _, r in links.iterrows()}

    def rng(src, dst, kind, fmt='{:+.2f}'):
        a, b = (fmt.format(L[(src, dst)][f'{kind}_{y}']).replace('-', '−') for y in ('2025', '2026'))
        return f'{a} in 2025 and {b} in 2026'

    section('Why it happens', 'the OXXO dependency system')
    st.markdown(f"<div class='note'>{n_sup} of {len(links)} arrows are supported by our data; {len(links) - n_sup} are hypotheses. "
                "Supported means a consistent association, not proof that one thing causes the other.</div>"
                "<div class='whykey'><span><i class='s'></i>Supported by our data</span><span><i class='h'></i>Hypothesis</span>"
                "<span><b>+</b> both move the same way</span><span><b>−</b> they move in opposite ways</span>"
                "<span><i class='b'></i>Not measured</span><span><b class='o'>R1, R2</b> possible self-reinforcing loops</span>"
                f"</div><div class='whyfig'>{why_svg()}</div>"
                "<div class='note'>The number on each arrow is its row in the evidence table. The last line of each box is the "
                "dashboard view or model driver that shows it. On a phone, scroll the diagram sideways.</div>", unsafe_allow_html=True)

    section('What the diagram tells us')
    st.markdown(
        f"- **Online purchases come with declines, and declines come before a narrower set of merchants.** Users who buy more online "
        f"have more declines (rank correlation {rng('ecom', 'decl', 'across')}). After a month with more declines, the same user "
        f"buys from a less varied set of merchants (arrow 9; the effect is small: "
        f"{rng('decl', 'div', 'same_user')} standard deviations).\n"
        f"- **Cash-In is not linked to OXXO dependency in our data.** Across users the correlation is slightly negative "
        f"({rng('cash', 'oxxo', 'across')}) and for the same user it is about zero, so loop R2 is not confirmed.\n"
        f"- **We see no sign that declines push users back to OXXO.** Users with more declines use OXXO less "
        f"({rng('decl', 'oxxo', 'across')}), the opposite of what we expected.\n"
        f"- **Users who lean more on OXXO are slightly less likely to flip out** (arrow 22), and the link is weak. Buying rarely is "
        f"the stronger signal (arrow 18).\n"
        f"- **Loop R1 (top-ups, balance, declines) cannot be checked yet:** balance is not in the data, and the link from declines to "
        f"top-ups changes sign for OXXO-heavy users.")

    section('Where to see each part')
    miss = 'Not in any dashboard view or model driver.'
    HEAT = ('Open Personas heatmap', 'Personas', 'Heatmap')
    MODEL = ('Open Model drivers', 'Model', None)
    PARTS = [
        ('Funding: Cash-In and SPEI', 'Chart below. The data has the Cash-In share of funding; SPEI is everything else, so the two '
         'are one measurement. Neither is an input of the model.', []),
        ('Top-ups and balance', f'Top-ups: chart below (months with any funding). Balance: {miss[0].lower()}{miss[1:]}', []),
        ('Payroll cycles', f'{miss} Rows are monthly, so pay dates cannot be seen. All its arrows are hypotheses.', []),
        ('Payment declines', f"Personas heatmap (decline rate), model driver #{driver_rank['decline_rate']} of {len(xgb_drivers)} "
         'and chart below. The reason for each decline is not in our data.', [HEAT, MODEL]),
        ('Merchants', f"Model driver #{driver_rank['merchant_entropy']} (merchant diversity).", [MODEL]),
        ('Purchase frequency', f"Personas heatmap (purchases / month) and model driver #{driver_rank['tx_count']}"
         + (', the strongest.' if driver_rank['tx_count'] == 1 else '.'), [HEAT, MODEL]),
        ('Channel mix', f"Personas heatmap (e-commerce share) and model driver #{driver_rank['ecommerce_ratio']}.", [HEAT, MODEL]),
        ('Card mix', f'{miss} We only have the account level; physical vs. digital card is not recorded.', []),
        ('OXXO dependency and Flip-Out', f"Overview (OXXO spend share), model drivers #{driver_rank['oxxo_share']}, "
         f"#{driver_rank['non_oxxo_share_obs']} and #{driver_rank['oxxo_share_change']}, and Target list (Flip-Out scores).",
         [('Open Overview', 'Overview', None), ('Open Target list', 'Target list', None)]),
    ]
    with st.container(key='why_parts'):
        for start in range(0, len(PARTS), 3):
            for j, (col, (title, text, btns)) in enumerate(zip(st.columns(3), PARTS[start:start + 3])):
                with col.container(border=True, key=f'why_part_{start + j}'):
                    st.markdown(f"<div class='wpart'><div class='t'>{h(title)}</div><div class='d'>{h(text)}</div></div>", unsafe_allow_html=True)
                    if btns:
                        with st.container(horizontal=True):
                            for lab, tab, view in btns:
                                st.button(lab, key=f'why_{start + j}_{tab}', on_click=go_to, args=(tab, view))

    section('Funding and declines by persona', '2025, average user')
    fig = go.Figure()
    names = ['Cash-In share of funding', 'SPEI share (the rest)', 'Months with a top-up', 'Decline rate']
    for _, s in sys_personas.iterrows():
        vals = [s['cash_in_share'], 1 - s['cash_in_share'], s['months_with_topup'], s['decline_rate']]
        fig.add_bar(x=names, y=vals, name=s['name'], marker_color=COLOR[s['name']], text=[f'{v:.0%}' for v in vals],
                    textposition='outside', cliponaxis=False,
                    hovertemplate=f"<b>{s['name']}</b><br>%{{x}}: %{{y:.1%}}<extra></extra>")
    fig.update_layout(barmode='group', yaxis=dict(tickformat='.0%', range=[0, 1]))
    st.plotly_chart(style(fig, 380), width='stretch')
    st.caption('Cash-In share is similar in the four personas (77% to 80%), including the OXXO-Dependent Loyalist. '
               'Treating the rest of the funding as SPEI is our assumption.'
               if sys_personas['cash_in_share'].between(.765, .805).all() else
               'Treating the rest of the funding as SPEI is our assumption.')

    section('Evidence for each arrow')
    pick = st.segmented_control('Show', ['All', 'Supported', 'Hypothesis'], default='All', label_visibility='collapsed', key='why_pick') or 'All'
    t = links if pick == 'All' else links[links['status'] == pick]

    def two(r, kind, d=2):
        return '' if pd.isna(r[f'{kind}_2025']) else ' / '.join(f"{r[f'{kind}_{y}']:+.{d}f}" for y in ('2025', '2026')).replace('-', '−')

    st.dataframe(pd.DataFrame({
        '#': t['id'], 'Arrow': [f"{WHY[r['src']][0]} → {WHY[r['dst']][0]}" for _, r in t.iterrows()],
        'Sign': t['sign'].map(minus), 'Status': t['status'], 'Why': t['reason'].map(WHY_REASON),
        'Across users': [two(r, 'across') if r['kind'] != 'model' else '' for _, r in t.iterrows()],
        'Same user, next month': [two(r, 'same_user', 3) if r['kind'] != 'model' else '' for _, r in t.iterrows()],
        'OXXO-heavy users': [two(r, 'heavy') for _, r in t.iterrows()],
        'Flip-Out AUC': [' / '.join(f"{r[f'across_{y}']:.2f}" for y in ('2025', '2026')) if r['kind'] == 'model' else '' for _, r in t.iterrows()],
        'Flip-Out coefficient': [two(r, 'same_user') if r['kind'] == 'model' else '' for _, r in t.iterrows()],
    }), hide_index=True, width='stretch', height=38 + 35 * len(t))
    with st.expander('How an arrow earns "Supported"'):
        st.markdown(
            '- Each cell shows 2025 / 2026. An arrow must pass every check in both years.\n'
            '- **Across users:** rank correlation between user averages, at least 0.05 in size.\n'
            '- **Same user, next month:** when a user is above their own normal level this month, does the other variable move next month? '
            'Standardized effect of at least 0.02 whose 95% interval excludes zero, with the same sign. It controls for user, month, purchase '
            'frequency and the current level of the outcome.\n'
            '- **OXXO-heavy users** (at least 30% OXXO share): the across-user sign must not change. We added this check after seeing '
            'the merchant result; it can only turn a supported arrow into a hypothesis.\n'
            '- **Arrows into Flip-Out:** AUC at least 0.02 away from 0.50 (below 0.50 means a negative link) and a coefficient of at least '
            '0.05 with the same sign, in the two model snapshots (T1 and T2).\n'
            '- Shares come from a few purchases a month, and OXXO share and e-commerce share are parts of the same total, so some links are '
            'partly mechanical (arrow 15 is the clearest case). Flip-Out compares users with their own past, so users who buy rarely '
            'swing more.')

# ------------------------------------------------------------------ TARGET LIST
with tab_target:
    section('Who should Marketing contact for a Flip-Out campaign?', 'users ranked by the final XGBoost Flip-Out score')
    f1, f2, f3 = st.columns(3, gap='large')
    sel_p = f1.multiselect('Persona', ORDER, default=ORDER)
    sel_d = f2.multiselect('Score decile (1 = highest scores)', list(range(1, 11)), default=list(range(1, 11)))
    cap = f3.slider('Campaign capacity (% of the filtered users contacted)', 5, 30, 10, step=1, format='%d%%')

    pool = targets[targets['persona'].isin(sel_p) & targets['score_decile'].isin(sel_d)].sort_values('rank')
    if pool.empty:
        st.warning('No users match the filters.')
    else:
        n = len(pool)
        k = max(1, int(np.ceil(cap / 100 * n)))
        contact = pool.head(k)
        events = pool['actual_flip_out'].sum()
        captured = int(contact['actual_flip_out'].sum())
        random_hits = events * k / n
        kpi_row([
            kpi('Eligible users', f'{n:,}', None if n == len(targets) else f'of {len(targets):,} eligible', 0,
                help='Users scored on 31-May-2026 that match the persona and decile filters'),
            kpi('Users to contact', f'{k:,}', help=f'{cap}% of {n:,} filtered users'),
            kpi('Flip-outs captured (model)', f'{captured:,}', f'{captured - random_hits:+,.0f} vs random',
                sgn(captured - random_hits, 0.5)),
            kpi('Flip-outs captured (random)', f'{random_hits:,.0f}',
                help='Flip-outs a random selection of the same size would capture'),
            kpi('Lift vs random', f'{captured / random_hits:.2f}x' if random_hits else '-',
                help='Flip-outs captured by the model / flip-outs a random selection of the same size would capture'),
        ])

        left, right = st.columns([3, 2], gap='large')
        with left:
            section('Cumulative flip-outs captured', 'backtest Jun-Jul 2026')
            y = pool['actual_flip_out'].values
            x = np.arange(1, n + 1) / n
            cum = np.cumsum(y) / max(y.sum(), 1)
            step = max(1, n // 400)
            fig = go.Figure()
            fig.add_scatter(x=[0, 1], y=[0, 1], name='Random selection', mode='lines',
                            line=dict(color=GREY, dash='dash', width=2), hoverinfo='skip')
            fig.add_scatter(x=np.r_[0, x[::step]], y=np.r_[0, cum[::step]], name='Flip-Out model', mode='lines',
                            line=dict(color=PURPLE, width=2.5),
                            hovertemplate='Contact top %{x:.0%}<br>Capture %{y:.0%} of flip-outs<extra></extra>')
            fig.add_vline(x=k / n, line=dict(color=ORANGE, width=1.5, dash='dot'))
            fig.add_scatter(x=[k / n], y=[captured / max(events, 1)], mode='markers+text', showlegend=False,
                            marker=dict(size=11, color=ORANGE, line=dict(color=WHITE, width=2)),
                            text=[f'  {captured / max(events, 1):.0%} captured at {cap}%'], textposition='middle right',
                            hoverinfo='skip')
            fig.update_layout(xaxis=dict(title='% of filtered users contacted (by score)', tickformat='.0%', range=[0, 1]),
                              yaxis=dict(title='% of flip-outs captured', tickformat='.0%', range=[0, 1.02]))
            st.plotly_chart(style(fig, 400), width='stretch')
        with right:
            section('Distribution of the Flip-Out score', f'top {cap}% contacted')
            HIST_BLUE, HIST_ORANGE, HIST_INK = LIGHT_BLUE, ORANGE, '#52514e'     # Spin blue / Spin orange
            cutoff = contact['flipout_score'].min()                  # score of the last user inside the top cap%
            bins = np.linspace(0, 1, 41)                             # 40 bins of width 0.025
            centers = (bins[:-1] + bins[1:]) / 2
            in_list = pool.index.isin(contact.index)
            h_out, _ = np.histogram(pool.loc[~in_list, 'flipout_score'], bins=bins)
            h_in, _ = np.histogram(pool.loc[in_list, 'flipout_score'], bins=bins)

            fig = go.Figure()
            fig.add_bar(x=centers, y=h_out, width=0.025, marker_color=HIST_BLUE,
                        name=f'Not contacted ({100 - cap}%, {n - k:,} users)',
                        hovertemplate='Score ≈ %{x:.2f}<br>%{y:,} users<extra>Not contacted</extra>')
            fig.add_bar(x=centers, y=h_in, width=0.025, marker_color=HIST_ORANGE,
                        name=f'Contacted - top {cap}% ({k:,} users)',
                        hovertemplate='Score ≈ %{x:.2f}<br>%{y:,} users<extra>Contacted</extra>')
            fig.add_vline(x=cutoff, line=dict(color=HIST_INK, width=1.5, dash='dash'),
                          annotation_text=f'Top {cap}% cut-off = {cutoff:.3f}<br>{k:,} users contacted',
                          annotation_position='top right', annotation_font=dict(color=HIST_INK, size=11))
            fig.update_traces(marker_line=dict(color='white', width=0.5))
            fig.update_layout(barmode='stack', bargap=0,
                              xaxis=dict(title='Predicted Flip-Out score', range=[0, 1]),
                              yaxis_title='Number of users')
            st.plotly_chart(style(fig, 400), width='stretch')

        section(f'Contact list - top {k:,} users by Flip-Out score')
        show = contact[['rank', 'userId', 'persona', 'flipout_score', 'score_decile', 'avg_monthly_spend',
                        'oxxo_spend_share', 'account_age_days', 'cltv_mxn', 'actual_flip_out']].copy()
        show['oxxo_spend_share'] *= 100
        st.dataframe(show, hide_index=True, width='stretch', height=380, column_config={
            'rank': st.column_config.NumberColumn('Rank'),
            'userId': 'User',
            'persona': 'Persona',
            'flipout_score': st.column_config.ProgressColumn('Flip-Out score', min_value=0, max_value=1, format='%.2f'),
            'score_decile': st.column_config.NumberColumn('Decile'),
            'avg_monthly_spend': st.column_config.NumberColumn('Avg monthly spend', format='$%.0f'),
            'oxxo_spend_share': st.column_config.NumberColumn('OXXO share', format='%.0f%%'),
            'account_age_days': st.column_config.NumberColumn('Account age (d)', format='%d'),
            'cltv_mxn': st.column_config.NumberColumn('CLTV (MXN)', format='$%.0f'),
            'actual_flip_out': st.column_config.CheckboxColumn('Flipped out (backtest)')})
        st.download_button('Download contact list (CSV)', contact.to_csv(index=False).encode('utf-8'),
                           file_name=f'spin_flipout_targets_top{cap}pct.csv', mime='text/csv')
        st.caption('Scores from the final XGBoost model, as of 31-May-2026. "Flipped out" is the real outcome in Jun-Jul 2026 (out-of-time backtest), '
                   'used to compare the model with a random selection of the same size. Deciles are computed on all '
                   f"{len(targets):,} eligible users; capacity is applied to the filtered users. "
                   f"CLTV uses the commission set in Personas ({c_oxxo:.2%} OXXO / {c_out:.2%} outside).")

# ------------------------------------------------------------------ MODEL
with tab_model:
    cur, prev = card['current'], card['previous']

    # ---------- final (frozen) model, evaluated on the out-of-time snapshot T2
    import re

    def plain(t):
        """Experiment notes say "v1" for the previous models; show plain words instead."""
        for a, b in ((r'\bthe v1\b', 'the previous'), (r'\bfrom v1\b', 'from the previous model'), (r'\bv1\b', 'previous')):
            t = re.sub(a, b, t)
        return t

    rec = v2['recommended_final_model']
    tcv = next(e for e in v2['experiments'] if e['name'].startswith('Temporal CV'))
    frozen = {lab['label']: next(m for m in lab['models'] if m['selected']) for lab in tcv['labels']}
    fo = frozen['flip_out']
    ci = fo['t2']['ci95_customer_bootstrap']
    base = fo['t2']['base_rate']

    def ci_txt(m, k, pct=False):
        lo, hi = m['t2']['ci95_customer_bootstrap'][k]
        return f"{lo:.1%} - {hi:.1%}" if pct else f"{lo:.3f} - {hi:.3f}"

    section('How well the final Flip-Out model ranks users', 'XGBoost, out-of-time test on 31-May-2026 (T2)')
    st.markdown(f"<div class='note'>Flip-Out model: {h(fo['params'])}, 13 base features, refit on all monthly "
                f"snapshots Jun 2025 - Mar 2026. Frozen threshold {fo['frozen_threshold']:.3f}. "
                f"95% intervals from a 1,000-replicate customer bootstrap.</div>", unsafe_allow_html=True)
    kpi_row([
        kpi('PR-AUC (T2)', f"{fo['t2']['pr_auc']:.3f}", f"95% CI {ci_txt(fo, 'pr_auc')}", 0,
            help=f'Random selection = base rate {base:.3f}'),
        kpi('Capture at 10%', f"{fo['t2']['capture_top10']:.1%}", f"95% CI {ci_txt(fo, 'capture_top10', True)}", 0,
            help='Share of all flip-outs found by contacting the 10% of users with the highest scores'),
        kpi('Lift at 10%', f"{fo['t2']['lift_top10']:.2f}x", f"{fo['t2']['lift_top10'] - cur['lift_top10']:+.2f}x vs previous model",
            sgn(fo['t2']['lift_top10'] - cur['lift_top10'])),
        kpi('ROC-AUC (T2)', f"{fo['t2']['roc_auc']:.3f}", f"95% CI {ci_txt(fo, 'roc_auc')}", 0),
        kpi('Temporal CV PR-AUC', f"{fo['temporal_cv_pr_auc']['mean']:.3f}",
            f"± {fo['temporal_cv_pr_auc']['std']:.3f} over 4 folds", 0,
            help='Expanding-window CV: each fold trains only on snapshots at least 2 months before the validation month'),
    ])
    with st.expander('Why this model was frozen'):
        st.markdown(f"- **Basis:** {plain(rec['basis'])}\n- **Frozen:** {plain(rec['freeze'])}\n"
                    + '\n'.join(f'- {plain(w)}' for w in rec['why']))

    # ---------- previous vs final model (small multiples: one panel per metric, each on its own scale)
    section('Final vs. previous Flip-Out model', 'PR-AUC, ROC-AUC, precision and capture in the top 10%, same T2 test')
    st.markdown(
        "<div class='dcards'>"
        f"<div class='dcard' style='border-top:4px solid {LIGHT_BLUE}'><div class='dk'>Previous model</div>"
        f"<div class='dv'>Gradient boosting (HistGB)</div><div class='dn'>Trained on snapshot T1 only (Dec 2025) - "
        f"selected with random 5-fold CV on T1 (PR-AUC {card['cv_pr_auc']:.3f})</div></div>"
        f"<div class='dcard' style='border-top:4px solid {PURPLE}'><div class='dk'>Final model</div>"
        f"<div class='dv'>XGBoost, frozen</div><div class='dn'>Trained on monthly snapshots Jun 2025 - Mar 2026 - "
        f"selected with 4-fold temporal CV (PR-AUC {fo['temporal_cv_pr_auc']['mean']:.3f})</div></div>"
        "</div>", unsafe_allow_html=True)

    from plotly.subplots import make_subplots
    metrics = [('PR-AUC', 'pr_auc', base, False), ('ROC-AUC', 'roc_auc', 0.5, False),
               ('Precision in top 10%', 'precision_top10', base, True), ('Capture in top 10%', 'capture_top10', 0.10, True)]
    figc = make_subplots(rows=1, cols=4, subplot_titles=[m[0] for m in metrics], horizontal_spacing=0.06)
    names, colors = ['Random', 'Previous', 'Final'], [GREY, LIGHT_BLUE, PURPLE]
    for i, (title, k, rnd, pct) in enumerate(metrics, start=1):
        vals = [rnd, cur[k], fo['t2'][k]]
        lo, hi = ci[k]
        fmt = (lambda v: f'{v:.1%}') if pct else (lambda v: f'{v:.3f}')
        figc.add_trace(go.Bar(
            x=names, y=vals, marker=dict(color=colors, line=dict(width=0), cornerradius=4), width=0.62,
            text=[fmt(v) for v in vals], textposition='outside', textfont=dict(color=LABEL_INK, size=12),
            customdata=[['-'], ['-'], [f'{fmt(lo)} - {fmt(hi)}']],
            hovertemplate=f'<b>%{{x}}</b><br>{title}: %{{text}}<br>95% CI: %{{customdata[0]}}<extra></extra>',
            showlegend=False), row=1, col=i)
        figc.update_yaxes(range=[0, max(vals) * 1.18], tickformat='.0%' if pct else '.1f', row=1, col=i)
    figc.update_annotations(font=dict(size=13, color=LABEL_INK))
    figc = style(figc, 330, legend=False)
    figc.update_layout(margin=dict(l=10, r=10, t=36, b=10), bargap=0.3)
    figc.update_xaxes(showgrid=False)
    st.plotly_chart(figc, width='stretch')
    st.caption('Grey = random selection of the same size. Hover a Final bar for its 95% customer-bootstrap interval. '
               'Compare on T2: the two CV numbers use different schemes and are not directly comparable.')

    # ---------- lift of the three frozen final models
    section('Lift in the top 10% for each transition', 'Flip-Out, Flip-In liquidity and Flip-In commercial on T2; 1.0x = random')
    lab_names = {'flip_out': 'Flip-Out (spend moves outside OXXO)',
                 'flip_in_liquidity': 'Flip-In liquidity (starts adding cash) - new',
                 'flip_in_commercial': 'Flip-In commercial (starts buying at OXXO) - new'}
    rows = [(lab_names[l], m) for l, m in frozen.items()][::-1]
    lifts = [m['t2']['lift_top10'] for _, m in rows]
    lo_l = [m['t2']['ci95_customer_bootstrap']['lift_top10'][0] for _, m in rows]
    hi_l = [m['t2']['ci95_customer_bootstrap']['lift_top10'][1] for _, m in rows]
    figl = go.Figure(go.Bar(
        y=[n for n, _ in rows], x=lifts, orientation='h', width=0.5,
        marker=dict(color=PURPLE, line=dict(width=0), cornerradius=4),
        error_x=dict(type='data', symmetric=False, array=[h_ - v for h_, v in zip(hi_l, lifts)],
                     arrayminus=[v - l_ for v, l_ in zip(lifts, lo_l)], color=LABEL_INK, thickness=1.2, width=5),
        text=[f'{v:.2f}x' for v in lifts], textposition='inside', insidetextanchor='start',
        textfont=dict(color=WHITE, size=13),
        customdata=[[f"{m['t2']['base_rate']:.1%}", f"{m['t2']['precision_top10']:.1%}", f"{m['t2']['capture_top10']:.1%}",
                     f"{m['t2']['pr_auc']:.3f}"] for _, m in rows],
        hovertemplate=('<b>%{y}</b><br>Lift at 10%: %{x:.2f}x (whisker = 95% CI)<br>Event rate (random): %{customdata[0]}<br>'
                       'Precision in top 10%: %{customdata[1]}<br>Capture in top 10%: %{customdata[2]}<br>'
                       'PR-AUC: %{customdata[3]}<extra></extra>')))
    figl.add_vline(x=1, line=dict(color=GREY, width=1.5, dash='dot'),
                   annotation_text='random', annotation_position='top', annotation_font=dict(color=GREY, size=12))
    figl.update_xaxes(range=[0, max(hi_l) * 1.15], title='Lift in the top 10% (x)', ticksuffix='x')
    figl.update_yaxes(showgrid=False)
    st.plotly_chart(style(figl, 260, legend=False), width='stretch')

    with st.expander('Show the numbers as a table'):
        comp12 = pd.DataFrame({
            'Model': ['Random selection', 'Previous model, HistGB (Flip-Out)', 'Final model, XGBoost (Flip-Out)']
                     + [f'Final model, XGBoost ({lab_names[l].split(" (")[0]})' for l in ('flip_in_liquidity', 'flip_in_commercial')],
            'PR-AUC (T2)': [base, cur['pr_auc'], fo['t2']['pr_auc']] + [frozen[l]['t2']['pr_auc'] for l in ('flip_in_liquidity', 'flip_in_commercial')],
            'ROC-AUC (T2)': [0.5, cur['roc_auc'], fo['t2']['roc_auc']] + [frozen[l]['t2']['roc_auc'] for l in ('flip_in_liquidity', 'flip_in_commercial')],
            'Precision at 10%': [base, cur['precision_top10'], fo['t2']['precision_top10']] + [frozen[l]['t2']['precision_top10'] for l in ('flip_in_liquidity', 'flip_in_commercial')],
            'Capture at 10%': [0.10, cur['capture_top10'], fo['t2']['capture_top10']] + [frozen[l]['t2']['capture_top10'] for l in ('flip_in_liquidity', 'flip_in_commercial')],
            'Lift at 10%': [1.0, cur['lift_top10'], fo['t2']['lift_top10']] + [frozen[l]['t2']['lift_top10'] for l in ('flip_in_liquidity', 'flip_in_commercial')]})
        st.dataframe(comp12.style.format({'PR-AUC (T2)': '{:.3f}', 'ROC-AUC (T2)': '{:.3f}', 'Precision at 10%': '{:.1%}',
                                          'Capture at 10%': '{:.1%}', 'Lift at 10%': '{:.2f}x'}),
                     hide_index=True, width='stretch')

    # ---------- experiment log as a timeline
    section('How the final model was chosen', 'four experiments in order, each with its result and decision')
    xgb_s, smote, fin = v2['experiments'][:3]
    smote_c = {c['condition']: c for c in smote['conditions']}

    def runs_of(e):
        run = e.get('mlflow_run')
        if isinstance(run, dict):
            return [run['run_name']]
        return sorted({m['mlflow_run']['run_name'] for lab in e.get('labels', []) for m in lab['models']
                       if isinstance(m.get('mlflow_run'), dict)})

    steps = [
        (xgb_s, 'Flip-Out XGBoost + SMOTE',
         f"CV PR-AUC {xgb_s['cv_pr_auc_t1']['mean']:.3f}, below the previous model ({card['cv_pr_auc']:.3f})", 'rej', 'Rejected'),
        (smote, 'SMOTE vs. class weights vs. none',
         f"T2 PR-AUC: none {smote_c['GB (section 5.2 baseline)']['t2']['pr_auc']:.3f} - SMOTE "
         f"{smote_c['GB + SMOTE']['t2']['pr_auc']:.3f} - weights {smote_c['GB + class_weight=balanced']['t2']['pr_auc']:.3f}",
         'neu', 'No rebalancing'),
        (fin, 'Flip-In models (2 new labels)',
         f"Best CV PR-AUC: liquidity {max(m['cv_pr_auc_t1']['mean'] for m in fin['labels'][0]['models']):.3f} - "
         f"commercial {max(m['cv_pr_auc_t1']['mean'] for m in fin['labels'][1]['models']):.3f} (XGBoost)", 'ok', 'Kept'),
        (tcv, 'Temporal CV + bootstrap CIs',
         f"Flip-Out temporal CV PR-AUC: XGBoost {fo['temporal_cv_pr_auc']['mean']:.3f} vs HistGB "
         f"{next(m for m in tcv['labels'][0]['models'] if m['model'] == 'Gradient boosting')['temporal_cv_pr_auc']['mean']:.3f}",
         'fin', 'Frozen as final'),
    ]
    icon = {'rej': '&#10005;', 'neu': '&#61;', 'ok': '&#10003;', 'fin': '&#9733;'}
    cards = []
    for n, (e, title, result, cls, decision) in enumerate(steps, start=1):
        changed = ''.join(f'<li>{h(plain(c))}</li>' for c in e['what_changed_vs_v1'])
        run = ', '.join(runs_of(e)) or 'not logged'
        cards.append(
            f"<div class='xcard'><div class='xtop'><span class='xn'>{n}</span><span class='xd'>{h(e['date'])}</span></div>"
            f"<div class='xt'>{h(title)}</div><div class='xr'>{h(result)}</div>"
            f"<div class='xb {cls}'>{icon[cls]} {h(decision)}</div>"
            f"<details class='xdet'><summary>What changed</summary><ul>{changed}</ul>"
            f"<div class='xrun'>MLflow: {h(run)}</div></details></div>")
    st.markdown(f"<div class='xline'>{''.join(cards)}</div>", unsafe_allow_html=True)
    st.caption("Source: result tables in the project's Databricks volume and MLflow experiments, exported on "
               f"{v2['export']['created']} without rerunning anything.")

    st.divider()
    section('What drives the final model and who it captures', 'XGBoost, out-of-time test on 31-May-2026 (T2)')
    st.markdown(f"<div class='note'>{h(card['target'])}</div>", unsafe_allow_html=True)

    left, right = st.columns([3, 2], gap='large')
    with left:
        section('What drives the Flip-Out score', 'mean |SHAP| of the final XGBoost')
        d = xgb_drivers.sort_values('mean_abs_shap').tail(8)
        fig = go.Figure(go.Bar(x=d['mean_abs_shap'], y=d['driver'], orientation='h', marker_color=PURPLE,
                               customdata=d['direction'],
                               hovertemplate='<b>%{y}</b><br>Mean |SHAP|: %{x:.3f}<br>%{customdata}<extra></extra>'))
        fig.update_xaxes(title='Average impact on the Flip-Out score')
        st.plotly_chart(style(fig, 380, legend=False), width='stretch')
    with right:
        section('Direction of the top 5 drivers')
        for _, r in xgb_drivers.sort_values('mean_abs_shap', ascending=False).head(5).iterrows():
            arrow = 'raises' if r['lr_coefficient'] > 0 else 'lowers'
            st.markdown(f"- **{r['driver']}**: a higher value {arrow} the chance of a flip-out")
        st.caption('Direction taken from the standardized logistic regression coefficients.')
        st.success('**Takeaway:** flip-outs come from users who buy rarely and still lean on OXXO. Low-frequency, '
                   'OXXO-heavy users are the best campaign targets; frequent, diversified users have little room to flip.')

    scored = targets[['userId', 'persona', 'actual_flip_out']].merge(xgb_scores, on='userId', validate='1:1')
    top10 = scored.sort_values('rank').head(int(np.ceil(0.10 * len(scored))))      # top 10% by the final XGBoost score
    caught = top10[top10['actual_flip_out'] == 1]['persona'].value_counts().reindex(ORDER, fill_value=0)
    elig = targets['persona'].value_counts().reindex(ORDER, fill_value=0)
    flipped = targets.groupby('persona')['actual_flip_out'].sum().reindex(ORDER, fill_value=0)
    rate = flipped / elig

    def rgb(c):
        return tuple(int(c.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4))

    def ink(c):                                     # dark text on light fills, white on dark fills
        r, g, b = rgb(c)
        return '#1F1E24' if 0.299 * r + 0.587 * g + 0.114 * b > 150 else WHITE

    pl, pr = st.columns(2, gap='large')
    with pl:
        ALL = 'All flip-outs'
        dview = st.session_state.get('donut_view') or 'Captured (top 10%)'
        vals = flipped if dview == ALL else caught          # all real flip-outs vs. the ones captured in the top 10%
        if dview == ALL:
            section(f'{int(vals.sum()):,} flip-outs among eligible users, by persona', 'share of all flip-outs')
        else:
            section(f'{int(vals.sum()):,} flip-outs captured in the top 10%, by persona', 'share of the captured flip-outs')
        dview = st.segmented_control('Flip-outs view', ['Captured (top 10%)', ALL], default='Captured (top 10%)',
                                     key='donut_view', label_visibility='collapsed') or 'Captured (top 10%)'
        what = 'flip-outs' if dview == ALL else 'captured flip-outs'
        share = vals / vals.sum()
        figd = go.Figure(go.Pie(
            labels=ORDER, values=vals.values, hole=0.56, sort=False, direction='clockwise',
            marker=dict(colors=[COLOR[n] for n in ORDER], line=dict(color='rgba(0,0,0,0)', width=0)),
            text=[f'{v:.1%}' if v >= 0.03 else '' for v in share.values], texttemplate='%{text}',   # tiny slices: hover only
            textposition='inside', insidetextorientation='horizontal',
            insidetextfont=dict(color=[ink(COLOR[n]) for n in ORDER], size=14),
            customdata=elig.values, hovertemplate=f'<b>%{{label}}</b><br>%{{value:,}} {what} (%{{percent:.1%}})'
                                                  '<br>%{customdata:,} eligible users<extra></extra>'))
        figd.add_annotation(text=f"<b>{int(vals.sum()):,}</b>", showarrow=False, y=0.53, yref='paper',
                            font=dict(size=34, color=LABEL_INK))
        figd.add_annotation(text='flip-outs', showarrow=False, y=0.43, yref='paper', font=dict(size=16, color=LABEL_INK))
        figd = style(figd, 372)
        figd.update_layout(legend=dict(orientation='h', yanchor='top', y=-0.04, x=0.5, xanchor='center'),
                           margin=dict(l=10, r=10, t=10, b=10), uniformtext=dict(minsize=11, mode='hide'))
        st.plotly_chart(figd, width='stretch')
    with pr:
        PCT = 'Captured flip-outs (100%)'
        view = st.session_state.get('elig_view2') or 'Users'
        if view == 'Users':
            section(f'{int(elig.sum()):,} eligible users, by persona', 'users scored on 31-May-2026')
        else:
            section("Captured share of each persona's flip-outs", 'solid = captured, striped = not')
        view = st.segmented_control('Eligible users view', ['Users', PCT], default='Users',
                                    key='elig_view2', label_visibility='collapsed') or 'Users'
        eo = elig.index[::-1]
        if view == 'Users':
            figb = go.Figure(go.Bar(
                x=elig[eo].values, y=eo, orientation='h', width=0.6,
                marker=dict(color=[COLOR[n] for n in eo], line=dict(width=0), cornerradius=4),
                text=[f'{v:,} ({v / elig.sum():.1%})' for v in elig[eo].values], textposition='outside', cliponaxis=False,
                textfont=dict(color=LABEL_INK, size=13), customdata=rate[eo].values,
                hovertemplate='<b>%{y}</b><br>%{x:,} eligible users<br>Flip-Out rate %{customdata:.1%}<extra></extra>'))
            figb.update_xaxes(range=[0, elig.max() * 1.35], tickformat=',')
            figb = style(figb, 372, legend=False)
        else:
            hit = (caught / flipped)[eo].fillna(0)          # captured in the top 10% / all flip-outs of the persona
            base_c = [COLOR[n] for n in eo]
            stripe = ['rgba(255,255,255,0.8)' if ink(c) == WHITE else 'rgba(31,30,36,0.55)' for c in base_c]
            box = 'rgba(20,18,26,0.85)' if LABEL_INK != '#000000' else 'rgba(255,255,255,0.9)'
            figb = go.Figure()
            figb.add_bar(
                x=hit.values, y=eo, orientation='h', width=0.6, name='Captured in the top 10%',
                marker=dict(color=base_c, line=dict(width=0)),
                customdata=np.column_stack([caught[eo].values, flipped[eo].values]),
                hovertemplate=('<b>%{y}</b><br>Captured in the top 10%: %{x:.1%}<br>%{customdata[0]:,} of %{customdata[1]:,} '
                               'flip-outs<extra></extra>'))
            figb.add_bar(
                x=(1 - hit).values, y=eo, orientation='h', width=0.6, name='Not captured',
                marker=dict(color=base_c, line=dict(width=0),
                            pattern=dict(shape='/', bgcolor=base_c, fgcolor=stripe, size=7, solidity=0.35)),
                customdata=np.column_stack([(flipped - caught)[eo].values, flipped[eo].values]),
                hovertemplate=('<b>%{y}</b><br>Not captured: %{x:.1%}<br>%{customdata[0]:,} of %{customdata[1]:,} '
                               'flip-outs<extra></extra>'))
            for n in eo:
                inside = hit[n] >= 0.16                      # room for the label inside the solid part?
                figb.add_annotation(                          # captured %: bigger and bold
                    x=hit[n] / 2 if inside else hit[n], y=n, xanchor='center' if inside else 'left', xshift=0 if inside else 5,
                    showarrow=False, text=f'<b>{hit[n]:.1%}</b>', borderpad=3,
                    font=dict(color=ink(COLOR[n]) if inside else LABEL_INK, size=17),
                    bgcolor='rgba(0,0,0,0)' if inside else box)
            figb.update_layout(barmode='stack', uniformtext=dict(minsize=11, mode='hide'))
            figb.update_xaxes(range=[0, 1], tickformat='.0%')
            figb = style(figb, 372, legend=False)
        figb.update_yaxes(showgrid=False, tickfont=dict(color=LABEL_INK))
        st.plotly_chart(figb, width='stretch')
    big = (caught / caught.sum() - elig / elig.sum()).idxmax()
    st.caption(f"{big} is {elig[big] / elig.sum():.1%} of the eligible users but {caught[big] / caught.sum():.1%} of the flip-outs "
               f"captured in the top 10% (its flip-out rate is {rate[big]:.0%}). Top 10% by the final XGBoost score. "
               "In the 100% view each bar is all the flip-outs of one persona: the solid part was captured in the top 10%, "
               "the striped part was not.")


# ------------------------------------------------------------------ ACT (prioritized actions + pilot)
# Numbers come from data/actions.csv and data/pilot.json (notebook section 6); only wording and layout are here.
ACT_TEXT = {   # id: (action, what we would do, why: evidence behind it)
    'declines': ('Fix declined online payments',
                 'Show the balance before an online payment, offer a top-up when it is short, and explain each decline with a one-tap retry.',
                 'Arrows 14 and 9 are supported: online buyers have more declines, and declines come before a less varied set of '
                 'merchants. Arrow 10 (declines to purchases) was not confirmed, so the effect on spend is the open question.'),
    'retain': ('Win back spend that is falling',
               'Alert when spend drops 30% or more in three months, then send one personal offer at the merchants the user already uses.',
               'We can see the lost commission in the data; whether an offer recovers it is untested. Part of the drop would '
               'come back by itself, so a control group is needed here too.'),
    'recurring': ('Put recurring bills on the card',
                  'Invite users to move subscriptions, phone and utilities to Spin.',
                  'Highest commission per user of all personas, and active every month. The effect is untested.'),
    'variety': ('Reward a new type of merchant',
                'Small challenge: buy in one new type of merchant this month.',
                'Low purchase frequency and low merchant variety go with Flip-Out (arrows 18 and 19); more spend from it is untested.'),
    'firstbuy': ('Coupon for the first purchases outside OXXO',
                 'One coupon for two purchases at other merchants.',
                 'Users who flip out swap OXXO spend for other merchants and barely spend more, so each one earns little. The value is '
                 'an association, so it is an upper limit.'),
    'data': ('Record the missing data',
             'Log the reason of each decline, daily balance, payroll deposits, SPEI as its own field, and physical or digital card.',
             'Today these arrows cannot be tested at all. The decline reason is also needed to build the first action.'),
    'funding': ('Bonus to move users from Cash-In to SPEI',
                'Pay users to fund by transfer instead of cash.',
                'Cash-In is not linked to OXXO dependency in our data (arrows 6 and 7 were not confirmed).'),
}
EVIDENCE_W = {'partly supported': 0.75, 'untested': 0.5, 'not confirmed': 0.0, 'enabler': 0.0}
EFFORT_W = {'Low': 1, 'Medium': 2, 'High': 3}
pname = dict(zip(personas['persona_id'].astype(int).astype(str), personas['name']))
act = actions.copy()
act['month'] = (act['oxxo_spend'] * c_oxxo + act['out_spend'] * c_out).clip(lower=0)      # follows the commission sliders
for e in ('low', 'base', 'high'):
    act[f'year_{e}'] = act['month'] * 12 * act[f'effect_{e}']
act['score'] = act['year_base'] * act['evidence'].map(EVIDENCE_W) / act['effort'].map(EFFORT_W)
act['level'] = np.select([act['kind'].eq('enabler'), act['kind'].eq('none'), act['score'] >= .5 * act['score'].max(),
                          act['score'] >= .2 * act['score'].max()], ['Enabler', 'Do not fund yet', 'High', 'Medium'], 'Low')
act['order'] = act['score'].rank(ascending=False, method='first')
act.loc[act['kind'] == 'enabler', 'order'] = 1.5                                          # needed by the first action
act.loc[act['kind'] == 'none', 'order'] = 99
act = act.sort_values('order').reset_index(drop=True)
untestable = int((links['reason'] == 'not measured').sum() + (links['reason'] == 'no change over time').sum())


def kmoney(x):
    return f'${x / 1000:,.0f}k' if x >= 10000 else f'${x / 1000:,.1f}k' if x >= 1000 else f'${x:,.0f}'


def act_target(r):
    return 'All personas' if r['personas'] == 'all' else ' + '.join(pname[i] for i in str(r['personas']).split(','))


def act_impact(r):
    if r['kind'] == 'enabler':
        return f'<b>No direct revenue</b><span>Makes {untestable} untested arrows of the diagram testable</span>'
    if r['kind'] == 'none':
        return '<b>None expected</b><span>No link in our data</span>'
    return (f"<b>{h(kmoney(r['year_base']))} a year</b><span>range {h(kmoney(r['year_low']))} to {h(kmoney(r['year_high']))}; "
            f"{int(r['users']):,} users</span>")


def act_table():
    rows, n = [], 0
    for _, r in act.iterrows():
        title, what, _why = ACT_TEXT[r['id']]
        ranked = r['kind'] not in ('enabler', 'none')
        n += ranked
        cls = {'High': 'hi', 'Medium': 'me', 'Low': 'lo', 'Enabler': 'en'}.get(r['level'], 'no')
        label = f"{n}. {r['level']}" if ranked else r['level']
        rows.append(f"<tr><td><b>{h(title)}</b><span>{h(what)}</span></td><td>{h(act_target(r))}</td><td>{act_impact(r)}</td>"
                    f"<td>{r['effort']}</td><td><i class='{cls}'>{label}</i></td></tr>")
    return ("<div class='actwrap'><table class='acttab'><thead><tr><th>Action</th><th>Target persona</th><th>Expected impact</th>"
            f"<th>Effort</th><th>Priority</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>")


with tab_act:
    top, pm = act.iloc[0], pilot['metrics']
    ranked = act[~act['kind'].isin(['enabler', 'none'])]
    section('What to do first', 'prioritized actions')
    st.markdown("<div class='note'>Expected impact = extra commission per year (MXN) for the 50,000 users of the dataset, at the commissions "
                "set in Personas. Users and spend are data (Feb to Jul 2026); <b>the size of each effect and the effort are our assumptions</b>, "
                "because nobody has run these actions yet.</div>" + act_table(), unsafe_allow_html=True)
    st.markdown(
        f"- **Keep it cheap.** The first action is worth about {money(top['year_base'] / top['users'], 2)} per target user per year"
        .replace('$', '\\$') + f", and the coupon about "
        f"{money(float(act.loc[act['id'] == 'firstbuy', 'year_base'].iloc[0] / act.loc[act['id'] == 'firstbuy', 'users'].iloc[0]), 2)}"
        .replace('$', '\\$') + ". At these assumptions, spending more than that per target user loses money on commission alone.\n"
        f"- **Target with today's behaviour.** {pilot['migrated_1_to_2']:.0%} of the users labelled {pname['1']} in 2025 behave like "
        f"{pname['2']} in 2026, so this page uses the 2026 personas. The Personas tab describes 2025, and its sizes are different.\n"
        "- **A high Flip-Out score is not enough reason to contact someone.** The top 10% of the Target list flips out "
        f"{targets.nsmallest(int(np.ceil(0.10 * len(targets))), 'rank')['actual_flip_out'].mean():.0%} of the time before any of these actions. Only a control group shows who changes because of us.")
    with st.expander('How we set impact and priority'):
        st.markdown(
            '- **Priority score** = expected impact (base) x evidence / effort. Evidence: partly supported 0.75, untested 0.5, not confirmed 0. '
            'Effort: low 1, medium 2, high 3. High = at least half of the best score; Medium = at least a fifth.\n'
            '- **The order is not certain.** The ranges overlap: if the first action lands at the low end and the second at the high end, they swap.\n'
            '- **Effects assumed** (low, base, high): ' + '; '.join(
                f"{ACT_TEXT[r['id']][0].lower()}: {r['effect_low']:.0%}, {r['effect_base']:.0%}, {r['effect_high']:.0%} "
                + {'lift': 'more commission from the target users', 'recover': 'of the lost commission recovered',
                   'flipout': 'more of the users flip out (percentage points)'}[r['kind']] for _, r in ranked.iterrows()) + '.\n'
            + '\n'.join(f"- **{ACT_TEXT[r['id']][0]}.** {ACT_TEXT[r['id']][2]}" for _, r in act.iterrows())
            + '\n- Impact excludes the cost of each action. OXXO-Dependent users in the coupon row are the eligible users of the Target list.')
    with st.container(horizontal=True):
        st.button('Open the diagram (Why it happens)', key='act_why', on_click=go_to, args=('Why it happens',))
        st.button('Open Target list', key='act_target', on_click=go_to, args=('Target list',))

    section('Pilot: does fixing declines work?', 'randomized, with a control group')
    kpi_row([
        kpi('Eligible users', f"{pilot['users']:,}", help='At least 20% declines and at least 50% online purchases in Dec 2025 - May 2026, all personas'),
        kpi('Rise with no pilot running', f"{pilot['before_after_comm']:+.0%}", 'before / after, same users', 0,
            help='Commission per user, Jun-Jul 2026 vs. Dec 2025 - May 2026. No pilot was running: a before/after reading would call this a success'),
        kpi('Smallest lift we can detect', f"{pm['comm']['mde']:.1%}", 'commission per user', 0, help='80% power, 5% significance, 50/50 split, adjusting for the six months before'),
        kpi('False alarms in rehearsal', f"{pm['comm']['false_positive']:.1%}", 'target 5%', 0,
            help='2,000 random splits of the real Jun-Jul 2026 data with no action: share that looked significant'),
        kpi('Users to detect a 2% lift', f"{pilot['users_for_base']:,}", 'both groups', 0, help='More than the eligible users in this dataset; Spin has a larger base'),
    ])
    STEPS = [
        ('Question', 'Does showing the balance before paying, plus a clear reason and a one-tap retry after a decline, raise the commission we earn per user?'),
        ('Who', 'Users with at least 20% declines and at least 50% online purchases in the last six months. '
         f"{pilot['share_target']:.0%} of them belong to the two target personas. Freeze the list before starting."),
        ('Groups', 'Assign each user at random, 50% treatment and 50% control, balanced by persona and past commission. Control keeps today\'s app. '
                   'Neither group gets other campaigns.'),
        ('Length', 'Week 0: draw the groups and check they are equal. Weeks 1 to 8: run. Week 9: read the result once, with no early peeking.'),
        ('Success metric', f"Commission per user, treatment vs. control, adjusted for the six months before. All assigned users count, even if they never "
                           f"saw the message. First check: the decline rate must fall (we can detect a {pm['dec']['mde']:.1%} relative drop from {pm['dec']['mean']:.0%})."),
        ('Safety checks', 'Complaints, disputed or fraudulent payments, app errors. Also watch Flip-Out: declines and Flip-Out rise together (arrow 20), '
                          'so it may fall; it is not a success metric here.'),
        ('Decision', 'Scale if the decline rate fell and the whole 95% interval of the extra commission is above the cost per user. Stop if the whole interval is below it, '
                     'or a safety check fails. Otherwise, extend with more users. After scaling, keep 10% as a permanent control group.'),
    ]
    st.markdown("<div class='steps'>" + ''.join(f"<div class='s'><div class='t'>{a}</div><div class='d'>{h(b)}</div></div>" for a, b in STEPS)
                + "</div>", unsafe_allow_html=True)
    section('Why this proves it')
    st.markdown(
        f"- **The control group removes the growth that happens anyway.** Commission per eligible user rose {pilot['before_after_comm']:.0%} "
        "with no pilot running. Both groups share that growth, so only the difference between them is due to the action.\n"
        f"- **We rehearsed it on real data.** Over 2,000 random splits with no action, {pm['comm']['false_positive']:.1%} looked significant (5% expected). "
        f"When we added a {pm['comm']['mde']:.1%} lift, the test found it {pm['comm']['power_at_mde']:.0%} of the time.\n"
        f"- **Limit.** With {pilot['users']:,} users, a real 2% lift would be missed about half of the time (found {pilot['power_at_base']:.0%}). "
        f"To detect it, enrol about {round(pilot['users_for_base'], -2):,} users from Spin's full base.\n"
        "- The rehearsal uses past behaviour and assumes the same lift for everyone; the real spread may be larger. The data is synthetic, so recheck the "
        "sizes on Spin's live data before launch.")
