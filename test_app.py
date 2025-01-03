import unittest
from unittest.mock import Mock, patch
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app import app, generate_version_id
from model_registry import ModelRegistry, ModelVersioner
from monitor import ModelMonitor, DeploymentTracker
from deploy_manager import DeploymentManager, ModelPredictor, A/BTester

class TestApp(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True
        
    def test_health_endpoint(self):
        response = self.app.get('/health')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'healthy')
        
    def test_list_models(self):
        response = self.app.get('/models')
        self.assertEqual(response.status_code, 200)
        
    def test_register_model_missing_fields(self):
        response = self.app.post('/models', 
                                data=json.dumps({}),
                                content_type='application/json')
        self.assertEqual(response.status_code, 400)
        
    def test_generate_version_id(self):
        vid = generate_version_id()
        self.assertIsNotNone(vid)
        self.assertEqual(len(vid), 8)


class TestModelRegistry(unittest.TestCase):
    def setUp(self):
        self.registry = ModelRegistry(storage_path='test_models/storage')
        
    def test_model_versioner_create(self):
        versioner = ModelVersioner()
        version = versioner.create_version('test_model', '/path/to/model.pt', 'Initial version')
        self.assertEqual(version['version'], 'v1.0')
        
    def test_model_versioner_latest(self):
        versioner = ModelVersioner()
        versioner.create_version('test_model', '/path/to/model.pt')
        latest = versioner.get_latest('test_model')
        self.assertIsNotNone(latest)
        
    def test_model_versioner_all(self):
        versioner = ModelVersioner()
        versioner.create_version('test_model', '/path/to/model.pt')
        versioner.create_version('test_model', '/path/to/model2.pt')
        versions = versioner.get_all_versions('test_model')
        self.assertEqual(len(versions), 2)


class TestMonitor(unittest.TestCase):
    def setUp(self):
        self.monitor = ModelMonitor(metrics_file='test_metrics.json')
        
    def test_record_request(self):
        self.monitor.record_request('dep_123', 50.0, 200)
        stats = self.monitor.get_deployment_stats('dep_123')
        self.assertEqual(stats['total_requests'], 1)
        self.assertEqual(stats['avg_latency_ms'], 50.0)
        
    def test_error_rate(self):
        self.monitor.record_request('dep_456', 30.0, 200)
        self.monitor.record_request('dep_456', 40.0, 404)
        stats = self.monitor.get_deployment_stats('dep_456')
        self.assertEqual(stats['error_rate'], 50.0)
        
    def test_health_status(self):
        self.monitor.record_request('dep_789', 50.0, 200)
        health = self.monitor.get_health_status('dep_789')
        self.assertEqual(health['status'], 'healthy')


class TestDeploymentManager(unittest.TestCase):
    @patch('deploy_manager.requests')
    def test_health_check(self, mock_requests):
        mock_response = Mock()
        mock_response.json.return_value = {'status': 'healthy'}
        mock_requests.get.return_value = mock_response
        
        dm = DeploymentManager()
        result = dm.health_check()
        self.assertEqual(result['status'], 'healthy')


class TestABTester(unittest.TestCase):
    def setUp(self):
        self.dm = DeploymentManager()
        self.tester = A/BTester(self.dm)
        
    def test_create_experiment(self):
        exp = self.tester.create_experiment('test_exp', 'dep_a', 'dep_b', 50)
        self.assertEqual(exp['name'], 'test_exp')
        self.assertEqual(exp['traffic_split'], 50)
        
    def test_route_request(self):
        exp = self.tester.create_experiment('test_exp', 'dep_a', 'dep_b', 50)
        route = self.tester.route_request(exp, 'user_123')
        self.assertIn(route, ['dep_a', 'dep_b'])


if __name__ == '__main__':
    unittest.main()
