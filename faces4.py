import itertools
import math

import numpy as np
import plotly.graph_objects as go
import streamlit as st
import styles

# --------------------------------------------------
# 4-FACES: trådmodell av alla 4-dimensionella lådor x^a * x^b * x^c * x^d (a < b < c < d)
#
# Staplingen generaliserar pyramiden (3-faces). Axel i (0 till 3) har index j från i till n-4+i.
# Med C_i[m] = x^i + x^(i+1) + ... + x^(m-1) upptar block j intervallet
#   [ C_i[j], C_i[j+1] ]        på axlarna 3 och 4 (positivt håll)
#   [-C_i[j+1], -C_i[j] ]       på axlarna 1 och 2 (negativt håll)
# precis som i pyramid.py. Projektionen använder samma fyra riktningar som iso.py för n = 4
# (vinklarna 0, 45, 90 och 135 grader), vridna ROTATION_DEG grader. Med 135 blir axel 4
# (sidan x^(n-1)) lodrät.
# Figur 2 är samma stapling med sidan 1 utbytt mot 1 + v. Blocken som inte innehåller sidan 1
# (a >= 1) flyttas då bara som en helhet, så figur 2 förskjuts tillbaka så att de hamnar på samma
# ställe som i figur 1.
# --------------------------------------------------

DIM = 4
SIGNS = (-1, -1, 1, 1)  # axel 1 och 2 åt det negativa hållet, axel 3 och 4 åt det positiva
LINE_COLOR = "#FFFFFF"
BG_COLOR = "rgba(0,0,0,0)"
ROTATION_DEG = 135.0  # vrider hela figuren; 135 gör axel 4 (x^(n-1)) lodrät, positivt håll nedåt
MAX_N = 15  # n = 15 ger 1 365 block


def axis_directions():
    """Riktningarna från iso.py för n = 4 (k * 180/4 grader), vridna ROTATION_DEG grader."""
    return np.array([
        [math.cos(math.radians(k * 180.0 / DIM + ROTATION_DEG)),
         math.sin(math.radians(k * 180.0 / DIM + ROTATION_DEG))]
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


def build_edges(n, lengths, shift=(0.0, 0.0)):
    """
    Returnerar (kantsegment som x- och y-listor med None som avskiljare, antal block, antal kanter).
    Kanter som delas av grannblock ritas bara en gång. shift flyttar hela figuren i planet.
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
        xs.extend([p_lo[0] + shift[0], p_hi[0] + shift[0], None])
        ys.extend([p_lo[1] + shift[1], p_hi[1] + shift[1], None])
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

    lengths2 = math_data["lengths2_numeric"]
    v_num = lengths2[0] - lengths[0]
    dirs = axis_directions()
    d0 = dirs[0]

    with col_controls:
        rearrange = st.checkbox("Rearrange fig. 2", value=False, key="faces4_rearrange")

    xs1, ys1, n_blocks, n_edges = build_edges(n, lengths)

    # Figur 2 utan omordning: sidan 1 utbytt mot 1 + v. Blocken med a >= 1 förskjuts då exakt -v
    # längs axel 1. Vi flyttar tillbaka dem så att de ligger på samma ställe som i figur 1.
    xs2p, ys2p, _, _ = build_edges(n, lengths2, shift=(v_num * d0[0], v_num * d0[1]))

    # Rearrange: sidorna blir x, x^2, ..., x^(n-1), 1 + v (1 + v sist, på axlarnas längsta plats).
    # Blocken utan 1 + v har samma form som de oförändrade blocken i figur 1 men index minskat med 1
    # på varje axel, vilket ger en och samma förskjutning för alla: summan av SIGNS[i]*lengths[i]*riktning i.
    lengths2r = list(lengths[1:]) + [lengths2[0]]
    lock = sum(SIGNS[i] * lengths[i] * dirs[i] for i in range(DIM))
    xs2r, ys2r, _, _ = build_edges(n, lengths2r, shift=(lock[0], lock[1]))

    def extent(xs, ys):
        px = [v for v in xs if v is not None]
        py = [v for v in ys if v is not None]
        return min(px), max(px), min(py), max(py)

    b1, b2p, b2r = extent(xs1, ys1), extent(xs2p, ys2p), extent(xs2r, ys2r)
    # Samma sidoförflyttning i båda lägena, så att figur 1 och de låsta blocken står still.
    spacing = 0.1 * max(b1[1] - b1[0], b2p[1] - b2p[0], b2r[1] - b2r[0])
    dx = b1[1] + spacing - min(b2p[0], b2r[0])

    if rearrange:
        xs2, ys2, b2 = xs2r, ys2r, b2r
    else:
        xs2, ys2, b2 = xs2p, ys2p, b2p
    xs2 = [None if v is None else v + dx for v in xs2]

    x_min = min(b1[0], b2p[0] + dx, b2r[0] + dx)
    x_max = max(b1[1], b2p[1] + dx, b2r[1] + dx)
    y_min = min(b1[2], b2p[2], b2r[2])
    y_max = max(b1[3], b2p[3], b2r[3])
    cx, cy = (x_min + x_max) / 2, (y_min + y_max) / 2
    half_x = (x_max - x_min) / 2 * 1.05
    half_y = (y_max - y_min) / 2 * 1.05

    fig = go.Figure()
    for xs, ys in ((xs1, ys1), (xs2, ys2)):
        fig.add_trace(go.Scatter(
            x=xs, y=ys, mode="lines",
            line=dict(color=LINE_COLOR, width=styles.line_width(n, "faces4")),
            hoverinfo="skip", showlegend=False
        ))
    fig.update_layout(
        height=290,
        plot_bgcolor=BG_COLOR, paper_bgcolor=BG_COLOR,
        showlegend=False, dragmode=False,
        margin=dict(l=5, r=5, t=5, b=5),
        xaxis=dict(visible=False, range=[cx - half_x, cx + half_x], fixedrange=True),
        yaxis=dict(visible=False, range=[cy - half_y, cy + half_y], fixedrange=True,
                   scaleanchor="x", scaleratio=1),
    )

    with col_plot:
        st.plotly_chart(fig, use_container_width=True,
                        config={'displayModeBar': False, 'scrollZoom': False},
                        key="faces4_plot")
    with col_controls:
        st.caption(f"{n_blocks} blocks")
