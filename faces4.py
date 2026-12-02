import itertools
import math

import numpy as np
import plotly.graph_objects as go
import streamlit as st

# --------------------------------------------------
# 4-FACES: trådmodell av alla 4-dimensionella lådor x^a * x^b * x^c * x^d (a < b < c < d)
#
# Staplingen generaliserar pyramiden (3-faces). Axel i (0 till 3) har index j från i till n-4+i.
# Med C_i[m] = x^i + x^(i+1) + ... + x^(m-1) upptar block j intervallet
#   [ C_i[j], C_i[j+1] ]        på axlarna 3 och 4 (positivt håll)
#   [-C_i[j+1], -C_i[j] ]       på axlarna 1 och 2 (negativt håll)
# precis som i pyramid.py. Projektionen använder samma fyra riktningar som iso.py för n = 4,
# alltså vinklarna 0, 45, 90 och 135 grader.
# --------------------------------------------------

DIM = 4
SIGNS = (-1, -1, 1, 1)  # axel 1 och 2 åt det negativa hållet, axel 3 och 4 åt det positiva
LINE_COLOR = "#FFFFFF"
BG_COLOR = "rgba(0,0,0,0)"
LINE_WIDTH = 0.5
MAX_N = 15  # n = 15 ger 1 365 block


def axis_directions():
    """Samma riktningar som iso.py för n = 4: vinklarna k * 180/4 grader."""
    return np.array([
        [math.cos(math.radians(k * 180.0 / DIM)), math.sin(math.radians(k * 180.0 / DIM))]
        for k in range(DIM)
    ])


def boundary_values(lengths, n):
    """vals[i][m] = positionen för gräns m på axel i (med tecken)."""
    vals = []
    for i in range(DIM):
        row = {}
        cum = 0.0
        # C_i[m] = sum(lengths[i:m]); m går från i till n-1 (+1 för blockets övre gräns)
        for m in range(i, n + 1):
            row[m] = SIGNS[i] * cum
            if m < n:
                cum += lengths[m]
        vals.append(row)
    return vals


def block_list(n):
    """Alla block (a, b, c, d) med a < b < c < d, lagervis (d växande)."""
    return [t for t in itertools.combinations(range(n), DIM)]


def build_edges(n, lengths):
    """
    Returnerar (kantsegment som x- och y-listor med None som avskiljare, antal block, antal kanter).
    Kanter som delas av grannblock ritas bara en gång.
    """
    vals = boundary_values(lengths, n)
    dirs = axis_directions()
    blocks = block_list(n)

    edges = set()
    for block in blocks:
        for axis in range(DIM):
            others = [i for i in range(DIM) if i != axis]
            for choice in itertools.product((0, 1), repeat=DIM - 1):
                m = [0] * DIM
                for i, bit in zip(others, choice):
                    m[i] = block[i] + bit
                m[axis] = block[axis]  # nedre gränsen; kanten går från m till m + 1 på denna axel
                edges.add((axis, tuple(m)))

    xs, ys = [], []
    for axis, m in edges:
        lo = list(m)
        hi = list(m)
        hi[axis] = m[axis] + 1
        p_lo = sum(vals[i][lo[i]] * dirs[i] for i in range(DIM))
        p_hi = sum(vals[i][hi[i]] * dirs[i] for i in range(DIM))
        xs.extend([p_lo[0], p_hi[0], None])
        ys.extend([p_lo[1], p_hi[1], None])
    return xs, ys, len(blocks), len(edges)


def render(math_data):
    n = math_data["n"]
    lengths = math_data["lengths1_numeric"]

    col_plot, col_controls = st.columns([8, 2])

    if n < DIM:
        with col_plot:
            st.info("4-faces need at least n = 4 dimensions.")
        return
    if n > MAX_N:
        with col_plot:
            st.info(f"4-faces are only drawn up to n = {MAX_N}.")
        return

    xs, ys, n_blocks, n_edges = build_edges(n, lengths)

    # Kvadratisk vy med lite marginal
    px = [v for v in xs if v is not None]
    py = [v for v in ys if v is not None]
    cx, cy = (min(px) + max(px)) / 2, (min(py) + max(py)) / 2
    half = max(max(px) - min(px), max(py) - min(py)) / 2 * 1.05

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=xs, y=ys, mode="lines",
        line=dict(color=LINE_COLOR, width=LINE_WIDTH),
        hoverinfo="skip", showlegend=False
    ))
    fig.update_layout(
        height=290,
        plot_bgcolor=BG_COLOR, paper_bgcolor=BG_COLOR,
        showlegend=False, dragmode=False,
        margin=dict(l=5, r=5, t=5, b=5),
        xaxis=dict(visible=False, range=[cx - half, cx + half], fixedrange=True),
        yaxis=dict(visible=False, range=[cy - half, cy + half], fixedrange=True,
                   scaleanchor="x", scaleratio=1),
    )

    with col_plot:
        st.plotly_chart(fig, use_container_width=True,
                        config={'displayModeBar': False, 'scrollZoom': False},
                        key="faces4_plot")
    with col_controls:
        st.caption(f"{n_blocks} blocks")
