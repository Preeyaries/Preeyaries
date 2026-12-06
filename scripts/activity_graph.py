"""Draw a line graph of the last 31 days of GitHub contributions as an SVG.
Runs in GitHub Actions. Needs GITHUB_TOKEN and GH_USER in the environment."""
import json, os, sys, urllib.request
from datetime import date, timedelta

USER = os.environ.get("GH_USER", "Preeyaries")
DAYS = 31
OUT = sys.argv[1] if len(sys.argv) > 1 else "activity-graph.svg"


def fetch():
    end = date.today()
    start = end - timedelta(days=DAYS - 1)
    query = """query($login:String!,$from:DateTime!,$to:DateTime!){
      user(login:$login){contributionsCollection(from:$from,to:$to){
        contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""
    body = json.dumps({"query": query, "variables": {
        "login": USER, "from": f"{start}T00:00:00Z", "to": f"{end}T23:59:59Z"}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body, headers={
        "Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"})
    data = json.load(urllib.request.urlopen(req))
    if "errors" in data:
        raise SystemExit(data["errors"])
    days = [d for w in data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
            for d in w["contributionDays"]]
    days = [d for d in days if str(start) <= d["date"] <= str(end)]
    return [(d["date"], d["contributionCount"]) for d in days]


def svg(points):
    W, H, L, R, T, B = 840, 300, 56, 20, 48, 44
    pw, ph = W - L - R, H - T - B
    top = max(4, max(c for _, c in points))
    step = max(1, -(-top // 4))
    top = step * 4
    n = len(points)
    xy = [(L + pw * i / max(1, n - 1), T + ph - ph * c / top) for i, (_, c) in enumerate(points)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in xy)
    area = f"{L},{T + ph} " + line + f" {L + pw},{T + ph}"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Segoe UI, Helvetica, Arial, sans-serif">',
           '<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7aa2f7" stop-opacity=".35"/><stop offset="1" stop-color="#7aa2f7" stop-opacity="0"/></linearGradient></defs>',
           f'<rect width="{W}" height="{H}" rx="10" fill="#1a1b27"/>',
           f'<text x="{W/2}" y="28" fill="#70a5fd" font-size="15" font-weight="600" text-anchor="middle">{USER}\'s contributions, last {n} days</text>']
    for k in range(5):
        v = step * k
        y = T + ph - ph * v / top
        out.append(f'<line x1="{L}" y1="{y:.1f}" x2="{L + pw}" y2="{y:.1f}" stroke="#2a2e45" stroke-width="1"/>')
        out.append(f'<text x="{L - 10}" y="{y + 4:.1f}" fill="#9aa5ce" font-size="11" text-anchor="end">{v}</text>')
    for i, (d, _) in enumerate(points):
        if i % 3 == 0 or i == n - 1:
            x = xy[i][0]
            out.append(f'<text x="{x:.1f}" y="{H - 18}" fill="#9aa5ce" font-size="11" text-anchor="middle">{int(d[8:])}</text>')
    out.append(f'<polygon points="{area}" fill="url(#g)"/>')
    out.append(f'<polyline points="{line}" fill="none" stroke="#7aa2f7" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>')
    for (x, y), (d, c) in zip(xy, points):
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="#bb9af7"><title>{d}: {c}</title></circle>')
    out.append(f'<text x="{W/2}" y="{H - 4}" fill="#565f89" font-size="10" text-anchor="middle">Day of month</text>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    pts = json.load(open(os.environ["FAKE"])) if os.environ.get("FAKE") else fetch()
    open(OUT, "w").write(svg(pts))
    print("wrote", OUT, len(pts), "days")
