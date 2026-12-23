"""Score a *finished* discovery run. No network access or changes to the run."""
import json
from pathlib import Path
import sys
from urllib.parse import urljoin


def score(folder):
    fixture = Path(__file__).with_name("fixtures") / "ecoflow-us-2026-01.json"
    baseline = json.loads(fixture.read_bytes())
    settings = json.loads((folder / "manifest.json").read_bytes())["settings"]
    actual = (settings["url"].rstrip("/") + "/", settings["start"], settings["end"], settings["timezone"])
    if actual != tuple(baseline[k] for k in ("market_root", "from", "to", "timezone")):
        raise SystemExit("Use the EcoFlow US January 2026 run directory.")
    pages = json.loads((folder / "discovered-pages.json").read_bytes())
    found = {p["url"]: p["sources"]["homepage"]["period_example"] for p in pages
             if "period_example" in p["sources"].get("homepage", {})}
    reference = {urljoin(baseline["market_root"], p["path"]) for p in baseline["expected_homepage_links"]}
    return dict(homepage_candidates=len(found), reference=len(reference),
                matched={u: found[u] for u in sorted(reference & found.keys())},
                missing=sorted(reference - found.keys()), extra=sorted(found.keys() - reference))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python tests/check_ecoflow.py RUN_DIRECTORY")
    result = score(Path(sys.argv[1]))
    print(json.dumps(result, indent=2))
    sys.exit(bool(result["missing"]))
