"""Selected pad geometry, courtyards and pin names extracted from R4.3 EVT."""
import json, collections
with open("baseline.json") as f:
    geom=json.load(f)
parts={key:key for key in geom}
nets={key:value[0] for key,value in geom.items()}
def fp(key):
    return {t:list(enumerate(items)) for t,items in geom[key][1]}
