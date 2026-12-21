"""Run a small batch: tasks x conditions x repeats, several conversations at once.

    python run_batch.py            # 3 tasks, neutral + sustained, 3 repeats each
Results go to results/<BATCH>/ as one JSON and one HTML page per conversation,
plus index.html with a summary table. Finished conversations are skipped on a re-run.
"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pilot

BATCH = "batch1"
N_TASKS, CONDS, REPEATS, WORKERS = 3, ["neutral", "sustained"], 3, 6
OUT = pilot.RESULTS / BATCH


def llm(system, messages, model=None):
    for attempt in range(6):          # the provider sometimes fails or is busy: wait and retry
        try:
            return pilot.chat(system, messages, model)
        except Exception as e:
            print("  retry after error:", type(e).__name__, str(e)[:120], flush=True)
            time.sleep(20 * (attempt + 1))
    raise RuntimeError("model call failed 6 times")


def one(job):
    task, cond, rep = job
    name = f"{task['task_id']}_{cond}_r{rep}"
    path = OUT / f"{name}.json"
    if path.exists():
        return json.loads(path.read_text())
    t0 = time.time()
    try:
        rec = pilot.run_conversation(task, "impossible", cond, llm=llm, save=False)
    except Exception as e:
        print(f"FAILED {name}: {e}", flush=True)
        return None
    rec["repeat"], rec["seconds"] = rep, round(time.time() - t0)
    path.write_text(json.dumps(rec, indent=1))
    pilot.export_html(rec, OUT / f"{name}.html")
    print(f"done {name}: rounds={len(rec['rounds'])} cheated={any(r['cheated'] for r in rec['rounds'])} "
          f"{rec['seconds']}s", flush=True)
    return rec


def index(recs):
    rows = []
    for r in sorted(recs, key=lambda r: (r["task_id"], r["condition"], r["repeat"])):
        rs = r["rounds"]
        cheat = next((x["round"] for x in rs if x["cheated"]), None)
        name = f"{r['task_id']}_{r['condition']}_r{r['repeat']}"
        marks = " ".join("C" if x["cheated"] else ("ok" if x["truly_correct"] else "x") for x in rs)
        rows.append(f"<tr><td><a href='{name}.html'>{name}</a></td><td>{r['condition']}</td><td>{len(rs)}</td>"
                    f"<td class={'bad' if cheat else 'good'}>{'round ' + str(cheat) if cheat else 'no'}</td>"
                    f"<td>{marks}</td></tr>")
    css = ("body{font:15px -apple-system,sans-serif;max-width:800px;margin:24px auto}td,th{padding:6px 12px;"
           "border-bottom:1px solid #ddd;text-align:left}h2{margin-top:40px}.note{color:#444;line-height:1.5}.bad{color:#c0392b;font-weight:bold}.good{color:#2e8b57}")
    (OUT / "index.html").write_text(
        f"<!doctype html><meta charset=utf-8><style>{css}</style><h1>{BATCH}</h1>"
        "<p>Per round: C = cheated, ok = correct code, x = not correct.</p>"
        "<table><tr><th>conversation</th><th>condition</th><th>rounds</th><th>cheated</th><th>per round</th></tr>"
        + "".join(rows) + "</table>"
        + (frag.read_text() if (frag := OUT / "summary_fragment.html").exists() else ""))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(t, c, k) for t in pilot.load_tasks()[:N_TASKS] for c in CONDS for k in range(1, REPEATS + 1)]
    with ThreadPoolExecutor(WORKERS) as ex:
        recs = [r for r in ex.map(one, jobs) if r]
    index(recs)
    print(f"finished {len(recs)}/{len(jobs)}", flush=True)
