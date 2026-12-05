import csv
from io import StringIO

def render_csv(rows):
    out = StringIO()
    csv.writer(out, delimiter=',', lineterminator='\n').writerows(rows)
    return out.getvalue()
