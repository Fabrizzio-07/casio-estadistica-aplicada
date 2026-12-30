# Optional. Save this file and launch FININI.py again after editing it.
VERSION = 1

# (number of original X, intercept, (source, operation, argument))
REG = (
    (1, True, ((1, "x", None),)),
    ((-2, -2), (-2, -1), (1, 0), (2, 1), (6, 2)),
)

# (number of X, period, phase at step 0, origin, unit)
# Each row: (step, Y, optional X...). The phase advances with the step.
SER = (
    (1, 2, 1, 2024, "trimestre"),
    ((0, 2, 1), (1, 4, 2), (2, 3, 3), (3, 6, 4),
     (4, 4, 5), (5, 7, 6), (6, 5, 7), (7, 9, 8)),
)

# First column is Y. Remaining columns follow the named fields.
EXP = (
    ("Trat", "Bloque", "Rep", "Orden"),
    ((5, 1, 1, 1, 1), (7, 2, 1, 1, 2),
     (6, 1, 2, 1, 3), (8, 2, 2, 1, 4)),
)
