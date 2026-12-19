import os
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from app import app, CONFIG


class ContractTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        env = patch.dict(os.environ, HISTORY_DB=folder.name + '/runs.db', DATABASE_URL='')
        env.start()
        self.addCleanup(env.stop)
        self.client = TestClient(app)

    def test_demo(self):
        response = self.client.get('/api/demo')
        self.assertEqual(response.status_code, 200, response.text[:300])
        data = response.json()
        self.assertEqual(len(data['metrics']), 3)
        self.assertTrue(data['rows'])
        self.assertTrue(all(len(row) == len(data['columns']) for row in data['rows']))
        self.assertEqual(self.client.get('/api/history').json(), [])

    def test_submit_and_log(self):
        mode = CONFIG['modes'][0]
        response = self.client.post('/api/analyze', data={'mode': mode, 'query': CONFIG['query']})
        self.assertEqual(response.status_code, 200, response.text[:300])
        self.assertEqual(self.client.get('/api/history').json()[0][1], mode)

    def test_invalid_mode(self):
        self.assertEqual(self.client.post('/api/analyze', data={'mode': '?'}).status_code, 422)

    def test_empty_upload(self):
        response = self.client.post('/api/analyze', files={'files': ('bad', b'')})
        self.assertEqual(response.status_code, 422)
