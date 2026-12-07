import math

import plotly.graph_objects as go
import streamlit as st
import styles

# --------------------------------------------------
# SANN ISOMETRISKA AXLAR (120 grader mellan alla axlar)
# --------------------------------------------------
VX = (-math.cos(math.radians(30)), math.sin(math.radians(30)))  # ca (-0.866, 0.5)
VY = (math.cos(math.radians(30)), math.sin(math.radians(30)))   # ca (0.866, 0.5)
VZ = (0.0, -1.0)                                                # Rakt ner

# Så dras lagren isär i höjdled (när "Separate height" är ibockad). Lager k (0 = översta)
# flyttas nedåt. Varje lager flyttas ytterligare x + x^2 + ... + x^k ovanpå det som lagret ovanför
# flyttats (True), eller flyttas totalt x + x^2 + ... + x^k (False).
CUMULATIVE_SHIFTS = True

# Mellanrummen mellan lagren i figur 2 när Rearrange är ibockad (uppifrån och ner):
#   "scaled":    x^2, x^2+x^3, x^2+x^3+x^4, ... (figur 1:s mellanrum x, x+x^2, ... förstorade med x,
#                så att figur 2 blir figur 1 förstorad med x, även när lagren dras isär)
#   "by_height": x+x^2, x+x^2+x^3, ... (mellanrummet följer lagrets egen höjd, som i figur 1)
#   "same":      x, x+x^2, ... (exakt som i figur 1)
REARRANGED_GAP_RULE = "scaled"

LINE_COLOR = "#FFFFFF"
FILL_COLOR = "#0041BA"
SHADE_COLOR = "#003699"
BG_COLOR = "#0041BA"


def gap_size(m, x):
    """
    Mellanrummet under ett lager med höjden x^(m+1) i figur 1 (m = 1 för det översta lagret).
    CUMULATIVE_SHIFTS: x + x^2 + ... + x^m, annars x^m.
    """
    if CUMULATIVE_SHIFTS:
        return sum(x ** i for i in range(1, m + 1))
    return x ** m


def section_shift(k, x, first_gap=1, scale=1.0):
    """
    Hur långt lager nummer k (0 = översta) flyttas nedåt: summan av de k första mellanrummen.
    first_gap = vilket mellanrum (1, 2, ...) som hör till lagret ovanför det första gapet.
    """
    return scale * sum(gap_size(j + first_gap - 1, x) for j in range(1, k + 1))


def height_shifts(n, x, rearranged=False):
    """
    Förflyttning nedåt för varje lager (nyckel = z_power), räknat uppifrån: översta lagret
    står still. Med Rearrange styr REARRANGED_GAP_RULE.
    """
    first_gap, scale = 1, 1.0
    if rearranged and REARRANGED_GAP_RULE == "by_height":
        first_gap = 2      # översta lagret har höjd x^3, så det får mellanrummet som hör till x^3
    elif rearranged and REARRANGED_GAP_RULE == "scaled":
        scale = x
    return {z: section_shift(z - 2, x, first_gap, scale) for z in range(2, n)}


def width_gap_size(j, n, x):
    """
    Mellanrum j (1 = mellan yttersta sektionen och nästa) i sidled: x^(n-2) + x^(n-3) + ...,
    med j + 1 termer. Första mellanrummet är x^(n-2) + x^(n-3), nästa x^(n-2) + x^(n-3) + x^(n-4).
    """
    return sum(x ** (n - 1 - i) for i in range(1, j + 2))


def width_shifts(n, x, rearranged=False):
    """
    Förflyttning i x-riktningen för varje sektion (nyckel = a, blockens första index).
    Sektion a innehåller alla block (a, b, c) och har C(n-1-a, 2) block: 1, 3, 6, ... en triangel.
    Yttersta sektionen (a = n-3, ett block) står still och de andra flyttas bort från den.
    Med Rearrange förstoras mellanrummen med x (som i höjdled) när REARRANGED_GAP_RULE är "scaled".
    """
    scale = x if (rearranged and REARRANGED_GAP_RULE == "scaled") else 1.0
    shifts = {}
    for a in range(0, max(n - 2, 1)):
        m = n - 3 - a   # antal mellanrum mellan sektion a och den yttersta
        shifts[a] = scale * sum(width_gap_size(j, n, x) for j in range(1, m + 1))
    return shifts


def depth_gap_size(j, n, x):
    """
    Mellanrum j (1 = mellan främsta sektionen och nästa) i djupled (y-riktningen):
    x^(n-1) + x^(n-2) + ... med j termer. Första mellanrummet är x^(n-1), nästa x^(n-1) + x^(n-2).
    """
    return sum(x ** (n - i) for i in range(1, j + 1))


def depth_shifts(n, x, rearranged=False):
    """
    Förflyttning bakåt (längs +y) för varje sektion i djupled (nyckel = b, blockens andra index).
    Sektion b innehåller alla block (a, b, c). Främsta sektionen (b = n-2, bara lagret c = n-1)
    står still och de andra flyttas bakåt, bort från betraktaren.
    Med Rearrange förstoras mellanrummen med x när REARRANGED_GAP_RULE är "scaled".
    """
    scale = x if (rearranged and REARRANGED_GAP_RULE == "scaled") else 1.0
    shifts = {}
    for b in range(1, max(n - 1, 2)):
        m = n - 2 - b   # antal mellanrum mellan sektion b och den främsta
        shifts[b] = scale * sum(depth_gap_size(j, n, x) for j in range(1, m + 1))
    return shifts


def iso_point(px, py, pz):
    return (
        px * VX[0] + py * VY[0] + pz * VZ[0],
        px * VX[1] + py * VY[1] + pz * VZ[1]
    )


# --------------------------------------------------
# GEOMETRI (ritas senare; här räknas bara hörnen ut)
# --------------------------------------------------
def block_faces(lengths, a, b, z_power, offset_x, offset_y, offset_z):
    """De tre synliga ytorna i ett rätblock, som (hörn, fyllnadsfärg)."""
    x_size = lengths[a]
    y_size = lengths[b]
    z_size = lengths[z_power]

    xy = [
        iso_point(offset_x, offset_y, offset_z),
        iso_point(offset_x + x_size, offset_y, offset_z),
        iso_point(offset_x + x_size, offset_y + y_size, offset_z),
        iso_point(offset_x, offset_y + y_size, offset_z),
    ]
    yz = [
        iso_point(offset_x, offset_y, offset_z),
        iso_point(offset_x, offset_y + y_size, offset_z),
        iso_point(offset_x, offset_y + y_size, offset_z + z_size),
        iso_point(offset_x, offset_y, offset_z + z_size),
    ]
    xz = [
        iso_point(offset_x, offset_y, offset_z),
        iso_point(offset_x + x_size, offset_y, offset_z),
        iso_point(offset_x + x_size, offset_y, offset_z + z_size),
        iso_point(offset_x, offset_y, offset_z + z_size),
    ]
    return [(xy, FILL_COLOR), (yz, SHADE_COLOR), (xz, FILL_COLOR)]


def pyramid_faces(n, lengths, z_gap, x_gap, dx=0.0, dy=0.0, z_shifts=None, x_shifts=None, y_shifts=None):
    """Alla ytor i pyramiden i ritordning (bakre först), förskjutna med (dx, dy)."""
    faces = []
    for z_power in range(n - 1, 1, -1):
        offset_z = sum(lengths[p] for p in range(2, z_power)) + (z_power - 2) * z_gap
        if z_shifts:
            offset_z += z_shifts.get(z_power, 0.0)
        for b in range(1, z_power):
            offset_y = -sum(lengths[p] for p in range(1, b + 1))
            if y_shifts:
                offset_y += y_shifts.get(b, 0.0)
            for a in range(0, b):
                offset_x = -sum(lengths[p] for p in range(a + 1)) - a * x_gap
                if x_shifts:
                    offset_x += x_shifts.get(a, 0.0)
                for corners, fill in block_faces(
                    lengths, a, b, z_power, offset_x, offset_y, offset_z
                ):
                    faces.append(([(px + dx, py + dy) for px, py in corners], fill))
    return faces


def fix_point(lengths, z_power, b, a, z_gap, x_gap, z_shifts=None, x_shifts=None, y_shifts=None):
    """Hörnpunkt som pyramiderna linjeras upp efter (i höjdled)."""
    fz = sum(lengths[p] for p in range(2, z_power)) + (z_power - 2) * z_gap
    if z_shifts:
        fz += z_shifts.get(z_power, 0.0)
    fy = -sum(lengths[p] for p in range(1, b + 1))
    if y_shifts:
        fy += y_shifts.get(b, 0.0)
    fx = -sum(lengths[p] for p in range(a + 1)) - a * x_gap
    if x_shifts:
        fx += x_shifts.get(a, 0.0)
    return iso_point(fx, fy, fz)


def bounding_box(faces):
    xs = [p[0] for corners, _ in faces for p in corners]
    ys = [p[1] for corners, _ in faces for p in corners]
    return min(xs), max(xs), min(ys), max(ys)


def face_xy(corners):
    xs = [p[0] for p in corners] + [corners[0][0]]
    ys = [p[1] for p in corners] + [corners[0][1]]
    return xs, ys


# --------------------------------------------------
# RENDER
# --------------------------------------------------
def render(math_data, z_gap=0.0, x_gap=0.0):
    n = math_data["n"]
    if n < 3:
        st.info("3-faces need at least n = 3 dimensions.")
        return

    lengths1 = math_data["lengths1_numeric"]
    lengths2 = math_data["lengths2_numeric"]
    x_numeric = math_data["x_numeric"]

    # 1. LAYOUT MED TVÅ KOLUMNER (80% för diagrammet, 20% för reglage till höger)
    col_plot, col_controls = st.columns([8, 2])

    with col_controls:
        rotate = st.checkbox("Rearrange fig. 2", value=False, key="pyramid_rotate")
        separate_height = st.checkbox("Separate height", value=False, key="pyramid_sep_height")
        separate_x = st.checkbox("Separate x", value=False, key="pyramid_sep_x")
        separate_y = st.checkbox("Separate y", value=False, key="pyramid_sep_y")

    # 2. LÄNGDER FÖR FIGUR 2 (med och utan omordning)
    def lengths_for_fig2(rearranged):
        chosen = {}
        for i in range(n + 5):
            if rearranged:
                if i == n - 1:
                    chosen[i] = lengths2[0]
                else:
                    chosen[i] = lengths1[i + 1] if (i + 1) < len(lengths1) else x_numeric ** (i + 1)
            else:
                chosen[i] = lengths2[i] if i < len(lengths2) else x_numeric ** i
        return chosen

    # 3. FIGUR 1 OCH FIGUR 2. Figur 2 flyttas så att ett hörn (som tillhör ett block utan
    #    bredden 1 + v) hamnar på samma ställe i förhållande till figur 1. Mellanrummet
    #    mellan pyramiderna är ett enda gemensamt värde för båda lägena.
    def build_layout(sep_z, sep_x, sep_y):
        z_shifts = height_shifts(n, x_numeric) if sep_z else None
        x_shifts = width_shifts(n, x_numeric) if sep_x else None
        y_shifts = depth_shifts(n, x_numeric) if sep_y else None
        faces1 = pyramid_faces(n, lengths1, z_gap, x_gap, z_shifts=z_shifts, x_shifts=x_shifts,
                               y_shifts=y_shifts)
        box1 = bounding_box(faces1)
        f1_fix = fix_point(lengths1, n - 1, n - 2, n - 3, z_gap, x_gap, z_shifts, x_shifts, y_shifts)

        variants = {}
        for rearranged in (False, True):
            chosen = lengths_for_fig2(rearranged)
            if not rearranged:
                z, b, a = n - 1, n - 2, n - 3
            else:
                z, b, a = n - 2, n - 3, n - 4
            z, b, a = max(2, z), max(1, b), max(0, a)
            z_shifts2 = height_shifts(n, x_numeric, rearranged) if sep_z else None
            x_shifts2 = width_shifts(n, x_numeric, rearranged) if sep_x else None
            y_shifts2 = depth_shifts(n, x_numeric, rearranged) if sep_y else None
            f2_fix = fix_point(chosen, z, b, a, z_gap, x_gap, z_shifts2, x_shifts2, y_shifts2)
            dx_align = f1_fix[0] - f2_fix[0]
            dy = f1_fix[1] - f2_fix[1]
            box0 = bounding_box(pyramid_faces(n, chosen, z_gap, x_gap, dx_align, dy, z_shifts2, x_shifts2, y_shifts2))
            variants[rearranged] = (chosen, dx_align, dy, box0, z_shifts2, x_shifts2, y_shifts2)

        widest = max(
            [box1[1] - box1[0]] + [v[3][1] - v[3][0] for v in variants.values()]
        )
        spacing = 0.1 * widest
        # Gemensamt mellanrum: tillräckligt stort för att ingen av varianterna ska nå figur 1
        gap = max(box1[1] + spacing - v[3][0] for v in variants.values())

        placed = {}
        for rearranged, (chosen, dx_align, dy, _, z_shifts2, x_shifts2, y_shifts2) in variants.items():
            faces = pyramid_faces(n, chosen, z_gap, x_gap, dx_align + gap, dy, z_shifts2, x_shifts2, y_shifts2)
            placed[rearranged] = (faces, bounding_box(faces))
        return faces1, box1, placed

    layouts = {(sz, sx, sy): build_layout(sz, sx, sy)
               for sz in (False, True) for sx in (False, True) for sy in (False, True)}
    faces1, box1, placed = layouts[(separate_height, separate_x, separate_y)]

    # 4. AXELGRÄNSER: räknas ut från alla hörn i ALLA lägen av Rearrange och av "Separate ...",
    #    så att inget hamnar utanför och så att blocken har samma storlek och figur 1 ligger
    #    still när man slår av eller på någon av kryssrutorna.
    boxes = []
    for _, layout_box1, layout_placed in layouts.values():
        boxes.append(layout_box1)
        boxes.extend(box for _, box in layout_placed.values())
    x_min = min(b[0] for b in boxes)
    x_max = max(b[1] for b in boxes)
    y_min = min(b[2] for b in boxes)
    y_max = max(b[3] for b in boxes)
    pad = 0.04 * max(x_max - x_min, y_max - y_min)
    x_range = [x_min - pad, x_max + pad]
    y_range = [y_min - pad, y_max + pad]

    # 5. RITA
    fig = go.Figure()
    for faces in (faces1, placed[rotate][0]):
        for corners, fill in faces:
            xs, ys = face_xy(corners)
            fig.add_trace(
                go.Scatter(
                    x=xs, y=ys,
                    mode="lines",
                    fill="toself",
                    fillcolor=fill,
                    line=dict(color=LINE_COLOR, width=styles.line_width(n, "pyramid")),
                    hoverinfo="skip", showlegend=False
                )
            )

    fig.update_layout(
        height=290,  # Matchar höjden på de andra diagrammen
        plot_bgcolor=BG_COLOR,
        paper_bgcolor=BG_COLOR,
        showlegend=False,
        dragmode=False,
        margin=dict(l=10, r=10, t=10, b=10),
        xaxis=dict(visible=False, range=x_range, fixedrange=True, constrain="domain"),
        yaxis=dict(visible=False, scaleanchor="x", scaleratio=1,
                   range=y_range, fixedrange=True, constrain="domain"),
    )

    with col_plot:
        st.plotly_chart(fig, use_container_width=True,
                        config={'displayModeBar': False, 'scrollZoom': False},
                        key="pyramid_combined_plot")
