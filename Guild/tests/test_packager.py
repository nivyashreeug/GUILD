import os
import shutil
from pathlib import Path
from unittest.mock import MagicMock, patch
from agents.packager import PackagerAgent

def test_packager_basic():
    bus = MagicMock()
    memory = MagicMock()
    
    # Ensure DEMO_MODE is set for the test
    os.environ["DEMO_MODE"] = "fast"
    
    packager = PackagerAgent("packager_1", bus, memory)
    
    # Clean up output dir if exists from previous runs
    test_proj_dir = Path("output/test_proj_1")
    if test_proj_dir.exists():
        shutil.rmtree(test_proj_dir)
        
    msg = {
        "project_id": "test_proj_1",
        "task_id": "task_1",
        "payload": {
            "files": {
                "app.py": "print('hello')",
                "requirements.txt": "flask\n"
            }
        }
    }

    # Patch subprocess to not actually run commands during unit test
    with patch("subprocess.run") as mock_run, patch("subprocess.Popen") as mock_popen, patch("subprocess.check_output", return_value=b"") as mock_check_output:
        packager.on_approved(msg)
        
        # Verify files were created
        assert (test_proj_dir / "app.py").exists()
        assert (test_proj_dir / "requirements.txt").exists()
        assert (test_proj_dir / "Dockerfile").exists()
        assert (test_proj_dir / "docker-compose.yml").exists()
        
        # Verify subprocess was called for local install and flask run (since DEMO_MODE=fast)
        mock_run.assert_called_once()
        args = mock_run.call_args[0][0]
        assert args[0] == "py"
        assert args[1] == "-m"
        assert args[2] == "pip"
        assert args[3] == "install"
        
        mock_popen.assert_called_once()
        popen_args = mock_popen.call_args[0][0]
        assert popen_args[0] == "py"
        assert popen_args[2] == "flask"
        assert popen_args[3] == "run"
        
        print("Packager test passed: Files generated and fast demo mode executed.")
        
    # Test fallback to docker
    os.environ["DEMO_MODE"] = "full"
    with patch("subprocess.run") as mock_run:
        packager.on_approved(msg)
        mock_run.assert_called_once()
        args = mock_run.call_args[0][0]
        assert args[0] == "docker-compose"
        assert args[1] == "up"
        assert args[2] == "-d"
        assert args[3] == "--build"
        print("Packager test passed: Docker fallback mode executed.")

if __name__ == "__main__":
    test_packager_basic()
