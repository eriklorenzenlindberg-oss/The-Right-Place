# --------------------------------------------------
# GEMENSAMMA LINJESTILAR
#
# Här styr du linjetjockleken för alla diagram på ett ställe. Ändra bara siffrorna nedan.
# Linjetjockleken är tjockast för små n och minskar jämnt (rakt) till den tunnaste, och blir
# sedan kvar där för större n.
# --------------------------------------------------

WIDTH_THICK = 1.5   # linjetjocklek för små n
WIDTH_THIN = 0.1    # tunnaste linjetjocklek (för stora n)
N_THICK = 2         # till och med detta n används WIDTH_THICK
N_THIN = 10         # från och med detta n används WIDTH_THIN


def line_width(n, scale=1.0):
    """
    Linjetjocklek för n. Mellan N_THICK och N_THIN minskar den jämnt.
    scale låter ett enskilt diagram finjusteras (till exempel scale=0.8 ger 20 % tunnare linjer).
    """
    if n <= N_THICK:
        width = WIDTH_THICK
    elif n >= N_THIN:
        width = WIDTH_THIN
    else:
        share = (n - N_THICK) / (N_THIN - N_THICK)
        width = WIDTH_THICK + share * (WIDTH_THIN - WIDTH_THICK)
    return round(width * scale, 2)
