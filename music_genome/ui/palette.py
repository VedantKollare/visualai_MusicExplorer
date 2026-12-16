"""Display-only colours; fixed endpoints preserve comparisons between charts."""
import altair as alt

INK = '#101a20'
TEXT = '#eeeae1'
SAGE = '#a6d4b8'
BLUE = '#91b8c8'
GOLD = '#ddc49a'
CORAL = '#d99984'
SEQUENTIAL = ['#1b2b32', '#34544f', '#658e7b', '#a6d4b8', '#e5efcf']
DIVERGING = ['#91b8c8', '#26363d', '#d99984']


def sequential(domain=(0, 1)):
    low, high = domain
    stops = [low + (high-low)*i/(len(SEQUENTIAL)-1) for i in range(len(SEQUENTIAL))]
    return alt.Scale(domain=stops, range=SEQUENTIAL)


def diverging(domain=(-1, 1)):
    return alt.Scale(domain=[domain[0], 0, domain[1]], range=DIVERGING)
