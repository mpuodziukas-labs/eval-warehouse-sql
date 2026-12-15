"""Small helpers behind the analyst queries (stdlib only)."""
import math


def chi2_p(x):
    """Survival function of chi-square with 1 degree of freedom: P(X >= x) = erfc(sqrt(x / 2))."""
    return math.erfc(math.sqrt(x / 2))
