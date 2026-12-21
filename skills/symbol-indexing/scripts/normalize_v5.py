"""Run whole-index normalization under the platform wrapper's existing lock."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from index_v4 import json_text, upsert
from v5_normalize import plan_normalization, scope_fingerprint


def run_normalization(root, config, *, apply=False):
    envelope, report = plan_normalization(root, config)
    has_changes = any(envelope.get(k) for k in ('sources', 'features', 'flows', 'bridges', 'summary_markdown'))
    report['status'] = 'ready' if has_changes else 'unchanged'
    if apply and has_changes:
        with TemporaryDirectory(prefix='index-normalize-') as directory:
            path = Path(directory) / 'update.json'
            path.write_text(json_text(envelope), encoding='utf-8')
            if scope_fingerprint(root, config) != report['scope_fingerprint']:
                raise SystemExit('Source scope changed during normalization. Retry.')
            with redirect_stdout(StringIO()):
                upsert(root, config, path)
        report['status'] = 'applied'
    print(json_text(report), end='')
    return report
