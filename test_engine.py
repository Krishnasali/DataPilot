import os
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

from app import app
from engine import dataset, infer, portable, experiment
from registry import register, activate, load, versions


class LifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.x,cls.y=dataset([], 'target')
        cls.spec,_=experiment(cls.x,cls.y)

    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        env=patch.dict(os.environ, MODEL_DIR=folder.name)
        env.start()
        self.addCleanup(env.stop)

    def test_equivalent_model(self):
        model=make_pipeline(StandardScaler(),LogisticRegression()).fit(self.x,self.y)
        saved=portable(model,self.x.columns,1.)
        scores=infer(saved,self.x.to_dict('records'))['probabilities']
        np.testing.assert_allclose(scores,model.predict_proba(self.x)[:,1])

    def test_rollback(self):
        a,b=register(self.spec),register(self.spec)
        for version in [a,b,a]:
            activate(version)
            self.assertEqual(load()[0],version)
        self.assertEqual(len(versions()['releases']),3)

    def test_invalid_schema(self):
        with self.assertRaises(ValueError):
            infer(self.spec,[{'wrong':1.}])

    def test_drift(self):
        shifted=self.x.head(70).copy()
        shifted['x0']+=10
        self.assertIn('x0',infer(self.spec,shifted.to_dict('records'))['drift_flags'])

    def test_prediction_api(self):
        client=TestClient(app)
        payload={'records':self.x.head(1).to_dict('records')}
        self.assertEqual(client.post('/api/models/predict',json=payload).status_code,404)
        version=register(self.spec)
        client.post(f'/api/models/{version}/activate')
        response=client.post('/api/models/predict',json=payload)
        self.assertEqual(response.json()['version'],version)
