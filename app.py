from flask import Flask, request, jsonify
import os
import json
import logging
from datetime import datetime
import hashlib
import shutil

app = Flask(__name__)

MODELS_DIR = os.path.join(os.path.dirname(__file__), "models")
VERSIONS_FILE = os.path.join(MODELS_DIR, "versions.json")
DEPLOYMENTS_FILE = os.path.join(MODELS_DIR, "deployments.json")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def ensure_dirs():
    os.makedirs(MODELS_DIR, exist_ok=True)
    os.makedirs(os.path.join(MODELS_DIR, "storage"), exist_ok=True)


def load_json(filepath, default=None):
    if default is None:
        default = {}
    if os.path.exists(filepath):
        with open(filepath, "r") as f:
            return json.load(f)
    return default


def save_json(filepath, data):
    with open(filepath, "w") as f:
        json.dump(data, f, indent=2)


def generate_version_id():
    return hashlib.md5(str(datetime.now()).encode()).hexdigest()[:8]


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy", "timestamp": datetime.now().isoformat()})


@app.route("/models", methods=["GET"])
def list_models():
    versions = load_json(VERSIONS_FILE)
    return jsonify({"models": versions})


@app.route("/models", methods=["POST"])
def register_model():
    data = request.json
    model_name = data.get("model_name")
    model_path = data.get("model_path")
    metadata = data.get("metadata", {})

    if not model_name or not model_path:
        return jsonify({"error": "model_name and model_path required"}), 400

    version_id = generate_version_id()
    version_info = {
        "version_id": version_id,
        "model_name": model_name,
        "model_path": model_path,
        "metadata": metadata,
        "registered_at": datetime.now().isoformat(),
        "status": "registered",
    }

    versions = load_json(VERSIONS_FILE)
    if model_name not in versions:
        versions[model_name] = []
    versions[model_name].append(version_info)
    save_json(VERSIONS_FILE, versions)

    logger.info(f"Registered model {model_name} version {version_id}")
    return jsonify({"version_id": version_id, "status": "registered"})


@app.route("/models/<model_name>/versions", methods=["GET"])
def get_versions(model_name):
    versions = load_json(VERSIONS_FILE)
    if model_name not in versions:
        return jsonify({"error": "Model not found"}), 404
    return jsonify({"versions": versions[model_name]})


@app.route("/deploy", methods=["POST"])
def deploy_model():
    data = request.json
    model_name = data.get("model_name")
    version_id = data.get("version_id")
    endpoint = data.get("endpoint")

    if not model_name or not version_id or not endpoint:
        return jsonify({"error": "model_name, version_id, and endpoint required"}), 400

    versions = load_json(VERSIONS_FILE)
    if model_name not in versions:
        return jsonify({"error": "Model not found"}), 404

    version = next(
        (v for v in versions[model_name] if v["version_id"] == version_id), None
    )
    if not version:
        return jsonify({"error": "Version not found"}), 404

    deployment = {
        "deployment_id": generate_version_id(),
        "model_name": model_name,
        "version_id": version_id,
        "endpoint": endpoint,
        "deployed_at": datetime.now().isoformat(),
        "status": "running",
        "metrics": {"requests": 0, "latency_avg": 0},
    }

    deployments = load_json(DEPLOYMENTS_FILE)
    deployments[deployment["deployment_id"]] = deployment
    save_json(DEPLOYMENTS_FILE, deployments)

    logger.info(f"Deployed {model_name}:{version_id} to {endpoint}")
    return jsonify({"deployment": deployment})


@app.route("/deployments", methods=["GET"])
def list_deployments():
    deployments = load_json(DEPLOYMENTS_FILE)
    return jsonify({"deployments": list(deployments.values())})


@app.route("/deployments/<deployment_id>/predict", methods=["POST"])
def predict(deployment_id):
    deployments = load_json(DEPLOYMENTS_FILE)
    if deployment_id not in deployments:
        return jsonify({"error": "Deployment not found"}), 404

    deployment = deployments[deployment_id]
    data = request.json

    predictions = {
        "deployment_id": deployment_id,
        "input": data,
        "prediction": [0.85, 0.15],
        "timestamp": datetime.now().isoformat(),
    }

    deployment["metrics"]["requests"] += 1
    save_json(DEPLOYMENTS_FILE, deployments)

    return jsonify(predictions)


@app.route("/deployments/<deployment_id>/metrics", methods=["GET"])
def get_metrics(deployment_id):
    deployments = load_json(DEPLOYMENTS_FILE)
    if deployment_id not in deployments:
        return jsonify({"error": "Deployment not found"}), 404

    return jsonify({"metrics": deployments[deployment_id]["metrics"]})


@app.route("/deployments/<deployment_id>", methods=["DELETE"])
def undeploy(deployment_id):
    deployments = load_json(DEPLOYMENTS_FILE)
    if deployment_id not in deployments:
        return jsonify({"error": "Deployment not found"}), 404

    deployments[deployment_id]["status"] = "stopped"
    deployments[deployment_id]["undeployed_at"] = datetime.now().isoformat()
    save_json(DEPLOYMENTS_FILE, deployments)

    return jsonify({"status": "stopped", "deployment_id": deployment_id})


if __name__ == "__main__":
    ensure_dirs()
    app.run(debug=True, port=5000)
