import os
import subprocess


def run(*args, cwd=None, timeout=30, body=None, raw=False, gh_token=None):
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(
            (
                "GH_TOKEN",
                "GITHUB_TOKEN",
                "GH_ENTERPRISE_TOKEN",
                "GITHUB_ENTERPRISE_TOKEN",
                "GIT_DIR",
                "GIT_WORK_TREE",
                "GIT_INDEX",
                "GIT_OBJECT",
                "GIT_ALTERNATE",
                "GIT_CONFIG_",
                "SSH_AUTH_SOCK",
                "GIT_SSH",
                "GIT_ASKPASS",
            )
        )
    }
    if gh_token:
        env["GH_TOKEN"] = gh_token
    env.update(GIT_TERMINAL_PROMPT="0", GIT_NO_REPLACE_OBJECTS="1", GH_PROMPT_DISABLED="1")
    result = subprocess.run(
        args, cwd=cwd, env=env, input=body, capture_output=True, timeout=timeout, check=True
    )
    return result.stdout if raw else result.stdout.decode().strip()


def git(cwd, *args, raw=False):
    return run("git", "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false", *args, cwd=cwd, raw=raw)
