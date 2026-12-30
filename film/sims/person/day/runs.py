import json, datetime as D
for r in json.load(open("runs.json", encoding="utf8")):
    a, b = (D.datetime.fromisoformat(r[k].replace("Z", "+00:00")) for k in ("createdAt", "updatedAt"))
    print(r["databaseId"], r["headBranch"], (r["displayTitle"] or "")[:40], r["conclusion"] or "running", a.astimezone().strftime("%H:%M"), round((b - a).total_seconds() / 60), "min")
