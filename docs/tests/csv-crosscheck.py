"""Cross-check Studio CSV against Python's independent stdlib CSV implementation.

Run: python docs/tests/csv-crosscheck.py
Requires only Python and Node already installed. Synthetic data; no network.
Raw export mode is intentional: Excel-safe mode may prefix formula-like strings.
"""
import csv
import io
import json
import os
from pathlib import Path
import random
import subprocess

ROOT = Path(__file__).resolve().parents[2]
SEED = 20261205


def main():
    rng = random.Random(SEED)
    atoms = ['', ' ', ',', '"', '\n', '\r', '\r\n', '001', 'é', '中', '🙂',
             '\ufeff', '=SUM(A1)', '+x', '-7', '@label', '\t', 'null', '0']
    cases = []
    # Guaranteed coverage of each special value, including a sole empty record.
    for value in atoms:
        cases.append((['value'], [[value]]))
    for _ in range(512):
        count = rng.randint(1, 5)
        fields = ['__proto__', 'constructor', 'field,three', 'field"four', 'field五'][:count]
        rows = [[''.join(rng.choice(atoms) for _ in range(rng.randint(0, 4)))
                 for _ in fields] for _ in range(rng.randint(0, 8))]
        cases.append((fields, rows))
    payload = []
    for fields, rows in cases:
        output = io.StringIO(newline='')
        writer = csv.writer(output, lineterminator='\r\n')
        writer.writerow(fields)
        writer.writerows(rows)
        payload.append({'fields': fields, 'items': [dict(zip(fields, row)) for row in rows],
                        'csv': output.getvalue()})

    script = """
const fs = require('node:fs');
const tools = require('./docs/assets/engine.js');
const cases = JSON.parse(fs.readFileSync(0, 'utf8'));
const results = cases.map(c => ({
  parsed: tools.parseCSV(c.csv),
  exported: tools.toCSV(c, {excelSafe:false})
}));
process.stdout.write(JSON.stringify({pid:process.pid, results}));
"""
    result = subprocess.run(['node', '-e', script], cwd=ROOT,
                            input=json.dumps(payload), text=True, capture_output=True,
                            timeout=30, check=True)
    response = json.loads(result.stdout)
    assert len(response['results']) == len(cases)
    for index, ((fields, rows), actual) in enumerate(zip(cases, response['results'])):
        expected = {'fields': fields, 'items': [dict(zip(fields, row)) for row in rows]}
        assert actual['parsed'] == expected, f'Python writer -> Studio parser failed at case {index}'
        decoded = list(csv.reader(io.StringIO(actual['exported'], newline=''), strict=True))
        assert decoded == [fields, *rows], f'Studio writer -> Python parser failed at case {index}'
    print(json.dumps({'seed': SEED, 'datasets': len(cases), 'direction_checks': len(cases) * 2,
                      'status': 'PASS', 'python_pid': os.getpid(), 'node_pid': response['pid']}))


if __name__ == '__main__':
    main()
