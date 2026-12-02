"""Render a generated preview for manual visual QA; no user files required."""
import io
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import app
from test_app import fixture

pdf, seal = fixture(3, True)
response = app.test_client().post('/api/preview', data={
    'pdf': (io.BytesIO(pdf), 'test.pdf'),
    'seal': (io.BytesIO(seal), 'seal.png'), 'page': '2',
})
assert response.status_code == 200
Path('tmp').mkdir(exist_ok=True)
Path('tmp/render-check.png').write_bytes(response.data)
