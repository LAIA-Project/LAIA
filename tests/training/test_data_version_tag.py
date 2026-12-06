"""Delivery records the DVC version of the Q4 data on every run and on the registered model."""
from scripts.training import frozen_delivery


class Client:
    def __init__(self):
        self.run_tags, self.version_tags = {}, {}

    def set_tag(self, run, key, value):
        self.run_tags.setdefault(run, {})[key] = value

    def log_metric(self, *args):
        pass

    def log_artifact(self, *args):
        pass

    def set_terminated(self, *args, **kwargs):
        pass

    def set_model_version_tag(self, name, version, key, value):
        self.version_tags[key] = value


class Tracker:
    def __init__(self):
        self.client = Client()

    def start(self, name, parameters):
        return name

    def publish(self, run, output, registered_name):
        return {"model_name": registered_name, "model_version": "1"}

    def failed(self, run):
        raise AssertionError("tracking failed")


def run_tracking(tmp_path):
    scores = {"macro_f1": 0.3}
    report = {"deployment_seed": 1, "model": "tree", "population": {"rows": 1}, "experiment": {},
              "finalists": [{"model": "tree", "recipe": "r"}],
              "results": {"tree": {"scores": scores, "seeds": [{"seed": 1, "scores": scores}]}}}
    tracker = Tracker()
    frozen_delivery.track_results(tracker, report, tmp_path, "winner")
    return tracker.client


def test_data_version_is_tagged_when_delivery_provides_it(tmp_path, monkeypatch):
    monkeypatch.setenv("LAIA_DATA_VERSION", "07b7308cb761bfa7bf01ac4ed174d5fd.dir")
    client = run_tracking(tmp_path)
    assert client.run_tags["tree"]["laia.q4_dvc_md5"] == "07b7308cb761bfa7bf01ac4ed174d5fd.dir"
    assert client.version_tags["laia.q4_dvc_md5"] == "07b7308cb761bfa7bf01ac4ed174d5fd.dir"


def test_no_data_version_tag_outside_delivery(tmp_path, monkeypatch):
    monkeypatch.delenv("LAIA_DATA_VERSION", raising=False)
    client = run_tracking(tmp_path)
    assert "laia.q4_dvc_md5" not in client.run_tags["tree"]
    assert "laia.q4_dvc_md5" not in client.version_tags
