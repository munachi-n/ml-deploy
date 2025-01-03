import os
import json
import hashlib
from datetime import datetime


class ModelRegistry:
    def __init__(self, storage_path="models/storage"):
        self.storage_path = storage_path
        self.versions_file = "models/versions.json"

    def _ensure_storage(self):
        os.makedirs(self.storage_path, exist_ok=True)

    def _compute_checksum(self, filepath):
        sha256 = hashlib.sha256()
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256.update(chunk)
        return sha256.hexdigest()

    def register_model(self, model_name, version, filepath, metadata=None):
        self._ensure_storage()

        model_id = hashlib.md5(f"{model_name}{version}".encode()).hexdigest()[:12]

        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Model file not found: {filepath}")

        checksum = self._compute_checksum(filepath)
        dest_path = os.path.join(self.storage_path, f"{model_id}.pt")

        import shutil

        shutil.copy(filepath, dest_path)

        model_info = {
            "model_id": model_id,
            "model_name": model_name,
            "version": version,
            "filepath": dest_path,
            "checksum": checksum,
            "metadata": metadata or {},
            "registered_at": datetime.now().isoformat(),
            "size_mb": os.path.getsize(dest_path) / (1024 * 1024),
        }

        return model_info

    def list_models(self):
        if not os.path.exists(self.versions_file):
            return []

        with open(self.versions_file, "r") as f:
            return json.load(f)

    def get_model(self, model_id):
        models = self.list_models()
        return next((m for m in models if m["model_id"] == model_id), None)

    def delete_model(self, model_id):
        model = self.get_model(model_id)
        if model and os.path.exists(model["filepath"]):
            os.remove(model["filepath"])
        return model is not None


class ModelVersioner:
    def __init__(self):
        self.versions = {}

    def create_version(self, model_name, model_path, description=""):
        if model_name not in self.versions:
            self.versions[model_name] = []

        version_num = len(self.versions[model_name]) + 1

        version = {
            "version": f"v{version_num}.0",
            "model_path": model_path,
            "description": description,
            "created_at": datetime.now().isoformat(),
        }

        self.versions[model_name].append(version)
        return version

    def get_latest(self, model_name):
        if model_name not in self.versions:
            return None
        return self.versions[model_name][-1]

    def get_all_versions(self, model_name):
        return self.versions.get(model_name, [])

    def rollback(self, model_name, version):
        if model_name not in self.versions:
            return None
        return next(
            (v for v in self.versions[model_name] if v["version"] == version), None
        )
