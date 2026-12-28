"""Source-checked broad Indian food banks for unranked review."""
from pathlib import Path
import json
from tools import india_food_regional_preview as shared

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "docs" / "planning" / "food-broad-preview.csv"
SPECS = {
    "india-traditional-drinks": (
        "Name a traditional non-alcoholic drink enjoyed in Indian cuisine.",
        "Prepared drinks with a documented Indian culinary association, not necessarily exclusive origin. No alcoholic, plain water, generic soft drinks or commercial brands. Regional names for the same drink count once.")
}
HOSTS = {"agritech.tnau.ac.in", "www.pib.gov.in", "www.incredibleindia.gov.in",
         "www.prod.incredibleindia.gov.in"}


def build_preview(path=LEDGER):
    return shared.build_preview(path, specs=SPECS, allowed_hosts=HOSTS)


if __name__ == "__main__":
    print(json.dumps(shared.check_preview(build_preview()), indent=2))
