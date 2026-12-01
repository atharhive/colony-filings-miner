
import sys, json
sys.path.insert(0,".")
from pathlib import Path
from src.service import FilingsService
a=FilingsService(Path(".cache")).answer("TEXAS INSTRUMENTS INC","2026-10-21")
print(json.dumps(a.as_dict(), indent=1))
