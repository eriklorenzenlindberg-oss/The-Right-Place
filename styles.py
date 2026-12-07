# --------------------------------------------------
# GEMENSAMMA LINJESTILAR
#
# Här styr du linjetjockleken för alla diagram på ett ställe. Ändra bara siffrorna nedan.
# Linjetjockleken är tjockast för små n och minskar jämnt (rakt) till den tunnaste, och blir
# sedan kvar där för större n.
# --------------------------------------------------

WIDTH_THICK = 1.0   # linjetjocklek för små n
WIDTH_THIN = 0.2    # tunnaste linjetjocklek (för stora n)
N_THICK = 2         # till och med detta n används WIDTH_THICK
N_THIN = 10         # från och med detta n används WIDTH_THIN

# Finjustering per diagram: 1.0 = samma linjetjocklek som kurvan ovan, 0.8 = 20 % tunnare osv.
DIAGRAM_SCALE = {
    "iso": 1.0,
    "semicircles": 2.0,
    "rectangles": 1.0,
    "pyramid": 1.0,
    "faces4": 1.0,
}

# Tunnare hjälplinjer (streckade linjer och diagonaler) som andel av huvudlinjen
SECONDARY_SCALE = 0.5

# Tjock markering av vald kombination i semicircles (fast tjocklek, oberoende av n)
HIGHLIGHT_WIDTH = 2.5


def line_width(n, diagram=None, scale=1.0):
    """
    Linjetjocklek för n. Mellan N_THICK och N_THIN minskar den jämnt.
    diagram är diagrammets namn ("iso", "semicircles", ...) och ger dess finjustering ur
    DIAGRAM_SCALE. scale multipliceras på ovanpå, till exempel SECONDARY_SCALE för hjälplinjer.
    """
    if n <= N_THICK:
        width = WIDTH_THICK
    elif n >= N_THIN:
        width = WIDTH_THIN
    else:
        share = (n - N_THICK) / (N_THIN - N_THICK)
        width = WIDTH_THICK + share * (WIDTH_THIN - WIDTH_THICK)
    width *= DIAGRAM_SCALE.get(diagram, 1.0) * scale
    return round(width, 2)
