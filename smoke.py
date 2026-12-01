
import sys, json
sys.path.insert(0,".")
from pathlib import Path
from src.service import FilingsService
svc=FilingsService(Path(".cache"))
for e,p in [("Apple Inc.","last 12 months"),("Tesla","last 12 months"),("Maersk","last 12 months")]:
    a=svc.answer(e,p); print(json.dumps({"q":f"{e} / {p}","status":a.status,"count":a.filing_count,"note":a.note,"first":a.filings[0][:80] if a.filings else None}))
