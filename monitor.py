import os
import json
from datetime import datetime, timedelta
from collections import defaultdict


class ModelMonitor:
    def __init__(self, metrics_file="models/metrics.json"):
        self.metrics_file = metrics_file
        self.metrics = self._load_metrics()

    def _load_metrics(self):
        if os.path.exists(self.metrics_file):
            with open(self.metrics_file, "r") as f:
                return json.load(f)
        return {"requests": [], "latency": [], "errors": [], "deployments": {}}

    def _save_metrics(self):
        with open(self.metrics_file, "w") as f:
            json.dump(self.metrics, f, indent=2)

    def record_request(self, deployment_id, latency_ms, status_code):
        if deployment_id not in self.metrics["deployments"]:
            self.metrics["deployments"][deployment_id] = {
                "total_requests": 0,
                "total_latency": 0,
                "errors": 0,
                "last_request": None,
            }

        dep = self.metrics["deployments"][deployment_id]
        dep["total_requests"] += 1
        dep["total_latency"] += latency_ms
        dep["last_request"] = datetime.now().isoformat()

        if status_code >= 400:
            dep["errors"] += 1

        self.metrics["requests"].append(
            {
                "deployment_id": deployment_id,
                "timestamp": datetime.now().isoformat(),
                "latency_ms": latency_ms,
                "status": status_code,
            }
        )

        self._save_metrics()

    def get_deployment_stats(self, deployment_id):
        if deployment_id not in self.metrics["deployments"]:
            return None

        dep = self.metrics["deployments"][deployment_id]
        avg_latency = (
            dep["total_latency"] / dep["total_requests"]
            if dep["total_requests"] > 0
            else 0
        )
        error_rate = (
            dep["errors"] / dep["total_requests"] if dep["total_requests"] > 0 else 0
        )

        return {
            "deployment_id": deployment_id,
            "total_requests": dep["total_requests"],
            "avg_latency_ms": round(avg_latency, 2),
            "error_rate": round(error_rate * 100, 2),
            "errors": dep["errors"],
            "last_request": dep["last_request"],
        }

    def get_all_stats(self):
        stats = {}
        for dep_id in self.metrics["deployments"]:
            stats[dep_id] = self.get_deployment_stats(dep_id)
        return stats

    def get_health_status(self, deployment_id):
        stats = self.get_deployment_stats(deployment_id)
        if not stats:
            return {"status": "unknown"}

        if stats["error_rate"] > 10:
            status = "unhealthy"
        elif stats["error_rate"] > 5:
            status = "degraded"
        else:
            status = "healthy"

        return {"status": status, "metrics": stats}

    def get_time_series(self, deployment_id, hours=24):
        cutoff = datetime.now() - timedelta(hours=hours)
        requests = [
            r
            for r in self.metrics["requests"]
            if r["deployment_id"] == deployment_id
            and datetime.fromisoformat(r["timestamp"]) > cutoff
        ]
        return requests

    def alert_on_threshold(
        self, deployment_id, error_threshold=10, latency_threshold=1000
    ):
        stats = self.get_deployment_stats(deployment_id)
        if not stats:
            return []

        alerts = []
        if stats["error_rate"] > error_threshold:
            alerts.append(f"High error rate: {stats['error_rate']}%")
        if stats["avg_latency_ms"] > latency_threshold:
            alerts.append(f"High latency: {stats['avg_latency_ms']}ms")

        return alerts


class DeploymentTracker:
    def __init__(self):
        self.active_deployments = {}

    def track(self, deployment_id, model_name, version, endpoint):
        self.active_deployments[deployment_id] = {
            "deployment_id": deployment_id,
            "model_name": model_name,
            "version": version,
            "endpoint": endpoint,
            "started_at": datetime.now().isoformat(),
            "uptime_seconds": 0,
        }

    def update_uptime(self):
        for dep in self.active_deployments.values():
            started = datetime.fromisoformat(dep["started_at"])
            dep["uptime_seconds"] = int((datetime.now() - started).total_seconds())

    def stop(self, deployment_id):
        if deployment_id in self.active_deployments:
            self.active_deployments[deployment_id]["ended_at"] = (
                datetime.now().isoformat()
            )
            return self.active_deployments.pop(deployment_id)
        return None

    def get_active(self):
        return list(self.active_deployments.values())
