"""Deployment checks use a mock Hub client; no token or network is required."""
import importlib.util
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

HF = Path(__file__).resolve().parents[1] / "hf"
sys.path.insert(0, str(HF))
try:
    spec = importlib.util.spec_from_file_location("hf_deploy_test", HF / "deploy.py")
    deploy_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(deploy_module)
finally:
    sys.path.remove(str(HF))


class DeployTests(unittest.TestCase):
    def api(self, private=True):
        api = Mock()
        api.repo_info.return_value = SimpleNamespace(private=private, sdk="docker")
        api.upload_folder.return_value = SimpleNamespace(oid="test-commit")
        api.list_repo_files.return_value = list(deploy_module.REQUIRED_FILES)
        return api

    def fake_prepare(self, dest, **kwargs):
        for name in deploy_module.REQUIRED_FILES:
            path = Path(dest) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("test", encoding="utf-8")

    def test_existing_private_space_does_not_require_creation_permission(self):
        api = self.api()
        with patch.object(deploy_module, "prepare", side_effect=self.fake_prepare):
            self.assertEqual(deploy_module.deploy(api, "owner/space", existing_only=True), "test-commit")
        api.create_repo.assert_not_called()
        self.assertEqual(api.upload_folder.call_args.kwargs["revision"], "main")
        api.list_repo_files.assert_called_once_with("owner/space", repo_type="space", revision="test-commit")

    def test_refuses_public_space_for_private_deployment(self):
        api = self.api(private=False)
        with self.assertRaises(ValueError):
            deploy_module.deploy(api, "owner/space", existing_only=True)
        api.upload_folder.assert_not_called()

    def test_refuses_private_space_for_public_deployment(self):
        api = self.api()
        with self.assertRaises(ValueError):
            deploy_module.deploy(api, "owner/space", public_demo=True, existing_only=True)
        api.upload_folder.assert_not_called()

    def test_incomplete_remote_upload_is_failure(self):
        api = self.api()
        api.list_repo_files.return_value = ["README.md"]
        with patch.object(deploy_module, "prepare", side_effect=self.fake_prepare):
            with self.assertRaisesRegex(RuntimeError, "Remote Space is incomplete"):
                deploy_module.deploy(api, "owner/space", existing_only=True)

    def test_running_status(self):
        api = self.api()
        api.get_space_runtime.return_value = SimpleNamespace(stage="RUNNING")
        deploy_module.wait_for_runtime(api, "owner/space", 1)
        api.get_space_runtime.assert_called_once_with("owner/space")

    def test_designated_private_space_gets_bound_marker(self):
        api = self.api()
        api.repo_info.return_value.visibility = "private"
        def inspect_upload(**kwargs):
            marker=Path(kwargs["folder_path"])/"deployment-mode.txt"
            self.assertEqual(marker.read_text(),"hf-private:ruslanmv/SentioPilot\n")
            return SimpleNamespace(oid="test-commit")
        api.upload_folder.side_effect=inspect_upload
        with patch.object(deploy_module,"prepare",side_effect=self.fake_prepare):
            deploy_module.deploy(api,"ruslanmv/SentioPilot",existing_only=True)

    def test_protected_space_is_not_private_app(self):
        api=self.api()
        api.repo_info.return_value.visibility="protected"
        with self.assertRaises(ValueError):
            deploy_module.deploy(api,"ruslanmv/SentioPilot",existing_only=True)
        api.upload_folder.assert_not_called()
