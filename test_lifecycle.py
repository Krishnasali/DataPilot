"""Run the dashboard-to-serving path without touching local model history."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import app


class EndToEndTests(unittest.TestCase):
    def test_register_activate_predict(self):
        with TemporaryDirectory() as folder, patch.dict(
            os.environ, MODEL_DIR=folder, HISTORY_DB=str(Path(folder) / 'runs.db'), DATABASE_URL=''
        ):
            client = TestClient(app)
            response = client.post('/api/analyze',data={'mode':'Register winner','query':'target'})
            self.assertEqual(response.status_code,200)
            registry = client.get('/api/models').json()
            self.assertIsNone(registry['active'])
            version = registry['models'][0]['version']
            promotion = client.post(f'/api/models/{version}/activate').json()
            self.assertEqual(promotion['active'],version)
            batch = {'records':[{f'x{i}':0.0 for i in range(6)}]}
            prediction = client.post('/api/models/predict',json=batch).json()
            self.assertEqual(prediction['version'],version)
            self.assertTrue(0 <= prediction['probabilities'][0] <= 1)
