import requests
import json
from datetime import datetime

class DeploymentManager:
    def __init__(self, base_url='http://localhost:5000'):
        self.base_url = base_url
        
    def register_model(self, model_name, model_path, metadata=None):
        response = requests.post(
            f'{self.base_url}/models',
            json={
                'model_name': model_name,
                'model_path': model_path,
                'metadata': metadata or {}
            }
        )
        return response.json()
    
    def list_models(self):
        response = requests.get(f'{self.base_url}/models')
        return response.json()
    
    def get_versions(self, model_name):
        response = requests.get(f'{self.base_url}/models/{model_name}/versions')
        return response.json()
    
    def deploy(self, model_name, version_id, endpoint):
        response = requests.post(
            f'{self.base_url}/deploy',
            json={
                'model_name': model_name,
                'version_id': version_id,
                'endpoint': endpoint
            }
        )
        return response.json()
    
    def list_deployments(self):
        response = requests.get(f'{self.base_url}/deployments')
        return response.json()
    
    def predict(self, deployment_id, data):
        response = requests.post(
            f'{self.base_url}/deployments/{deployment_id}/predict',
            json=data
        )
        return response.json()
    
    def get_metrics(self, deployment_id):
        response = requests.get(f'{self.base_url}/deployments/{deployment_id}/metrics')
        return response.json()
    
    def undeploy(self, deployment_id):
        response = requests.delete(f'{self.base_url}/deployments/{deployment_id}')
        return response.json()
    
    def health_check(self):
        try:
            response = requests.get(f'{self.base_url}/health')
            return response.json()
        except Exception as e:
            return {'status': 'unhealthy', 'error': str(e)}


class ModelPredictor:
    def __init__(self, deployment_manager):
        self.dm = deployment_manager
        
    def predict_single(self, deployment_id, features):
        result = self.dm.predict(deployment_id, {'features': features})
        return result.get('prediction', [])
    
    def predict_batch(self, deployment_id, features_list):
        results = []
        for features in features_list:
            pred = self.predict_single(deployment_id, features)
            results.append(pred)
        return results
    
    def classify(self, deployment_id, input_data):
        prediction = self.predict_single(deployment_id, input_data)
        return {
            'prediction': prediction,
            'class': 'positive' if prediction[0] > 0.5 else 'negative',
            'confidence': max(prediction)
        }


class A/BTester:
    def __init__(self, deployment_manager):
        self.dm = deployment_manager
        
    def create_experiment(self, name, deployment_a, deployment_b, traffic_split=50):
        return {
            'experiment_id': f'exp_{datetime.now().timestamp()}',
            'name': name,
            'deployment_a': deployment_a,
            'deployment_b': deployment_b,
            'traffic_split': traffic_split,
            'created_at': datetime.now().isoformat(),
            'status': 'running'
        }
    
    def route_request(self, experiment, user_id):
        if hash(user_id) % 100 < experiment['traffic_split']:
            return experiment['deployment_a']
        return experiment['deployment_b']
    
    def get_experiment_results(self, experiment_id):
        return {
            'experiment_id': experiment_id,
            'total_requests': 0,
            'version_a_requests': 0,
            'version_b_requests': 0,
            'version_a_errors': 0,
            'version_b_errors': 0
        }


if __name__ == '__main__':
    dm = DeploymentManager()
    print("Testing connection...")
    print(dm.health_check())
