from .build import ROOT, analyse, write
from .sample_data import generate

if __name__ == "__main__":
    if not (ROOT / "data" / "products.csv").exists():
        generate(ROOT / "data")
    result = analyse()
    write(result)
    waste = {rule: sum(r["wasted_value"] for r in result["rotation"] if r["rule"] == rule) for rule in ("fifo", "lifo")}
    print(f"{len(result['products'])} products, {result['days']} days up to {result['as_of']}")
    print(f"Waste, oldest first: {waste['fifo']:.2f} EUR | newest first: {waste['lifo']:.2f} EUR")
    print(f"Products to reorder: {sum(1 for p in result['products'] if p['order'])}")
    print("Dashboard: dashboard/index.html")
