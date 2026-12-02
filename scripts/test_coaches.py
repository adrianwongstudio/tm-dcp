"""Run directly: uv run scripts/test_coaches.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coaches


def row(*cells):
    return "<tr>" + "".join(f'<td style="width:15%">{c}</td>' for c in cells) + "</tr>"


HTML = ('<table id="club_coaches"><thead><tr><th>Club</th></tr></thead><tbody>'
        + row("872", "West", "COACH", "Ann Lee, DTM", "10/24/2026", "PENDING")
        + row("6676", "Night", "COACH", "Bo O&#39;Hara", "10/30/2026", "PENDING")
        + row("6676", "Night", "COACH", "Cy Wu", "10/30/2026", "PENDING")
        + row("2651", "Dale", "COACH", "Di Fox", "12/19/2024", "AWARDED")
        + "</tbody></table>")

assert coaches.parse(HTML) == {
    "00000872": [["Ann Lee, DTM", "2026-10-24"]],
    "00006676": [["Bo O'Hara", "2026-10-30"], ["Cy Wu", "2026-10-30"]],
}
assert coaches.parse("") == {}
assert coaches.parse("<html>Something went wrong</html>") is None
print("ok")
