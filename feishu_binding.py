"""Bind a named CLI profile to one independently confirmed, owner-operated app."""
from dataclasses import dataclass, field
from getpass import getpass, GetPassWarning
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import warnings


@dataclass(frozen=True)
class Destination:
    profile: str
    fingerprint: str
    owner: str = field(repr=False)


def executable():
    path = os.getenv("ALWAYS_ON_LARK_CLI") or shutil.which("lark-cli")
    if not path or not Path(path).is_absolute() or not Path(path).is_file():
        raise ValueError("Install lark-cli or set ALWAYS_ON_LARK_CLI to its absolute path")
    exe = Path(path)
    if os.name == "nt" and exe.suffix.lower() != ".exe":
        exe = exe.parent / "node_modules/@larksuite/cli/bin/lark-cli.exe"
        if not exe.is_file():
            raise ValueError("Set ALWAYS_ON_LARK_CLI to the native executable")
    return str(exe)


def run(args, secret=None):
    # Never forward CLI output, error text or subprocess command lines to logs.
    exe = executable()
    try:
        proc = subprocess.run(
            [exe, *args],
            input=secret,
            capture_output=True,
            encoding="utf-8",
            timeout=35,
        )
        if proc.returncode:
            raise ValueError()
        if secret is not None:
            return None
        data = json.loads(proc.stdout)
        if isinstance(data, dict):
            if data.get("ok") is False or data.get("code", 0) != 0:
                raise ValueError()
            return data.get("data", data)
        return data
    except (ValueError, OSError, subprocess.SubprocessError):
        raise ValueError(
            "Feishu CLI failed. Check the profile, access and connectivity locally."
        ) from None


def check_name(profile):
    if not isinstance(profile, str) or not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}", profile
    ):
        raise ValueError("Choose a short local profile name")
    if profile.lower().startswith(("cli_", "ou_", "om_", "sk-")):
        raise ValueError("Use a profile name, not a credential or identifier")


def hidden(prompt):
    if not sys.stdin.isatty():
        raise ValueError("Use an interactive terminal")
    with warnings.catch_warnings():
        warnings.simplefilter("error", GetPassWarning)
        try:
            return getpass(prompt)
        except (GetPassWarning, EOFError):
            raise ValueError("Hidden terminal input unavailable") from None


def identify(profile, expected=None):
    check_name(profile)
    args = ["--profile", profile]
    bot = run([*args, "whoami", "--as", "bot"])
    if (
        not isinstance(bot, dict)
        or bot.get("profile") != profile
        or bot.get("identity") != "bot"
        or bot.get("available") is not True
        or bot.get("brand") != "feishu"
    ):
        raise ValueError("A verified Feishu bot profile is required")
    app_id = bot.get("appId")
    if (
        not isinstance(app_id, str)
        or not re.fullmatch(r"cli_[a-zA-Z0-9]{8,64}", app_id)
        or (expected is not None and app_id != expected)
    ):
        raise ValueError("App ID mismatch")
    info = run(
        [
            *args,
            "api",
            "GET",
            "/open-apis/application/v6/applications/" + app_id,
            "--params",
            '{"lang":"zh_cn","user_id_type":"open_id"}',
            "--as",
            "bot",
        ]
    )
    app = info.get("app") if isinstance(info, dict) else None
    if (
        not isinstance(app, dict)
        or app.get("app_id") != app_id
        or not isinstance(app.get("owner"), dict)
    ):
        raise ValueError("Cannot verify app ownership")
    owner = app["owner"].get("owner_id")
    if (
        not isinstance(owner, str)
        or not re.fullmatch(r"ou_[A-Za-z0-9_-]{5,100}", owner)
        or app.get("creator_id") != owner
    ):
        raise ValueError(
            "Only a personal app with matching owner and creator is supported"
        )
    digest = hashlib.sha256(
        (profile + "\n" + app_id + "\n" + owner).encode()
    ).hexdigest()
    return Destination(profile, digest, owner)


def configure(profile, import_app):
    check_name(profile)
    app_id = hidden("请输入本人创建且仍由本人持有的 App ID（隐藏输入） ").strip()
    if not re.fullmatch(r"cli_[a-zA-Z0-9]{8,64}", app_id):
        raise ValueError("Invalid App ID")
    if import_app:
        profiles = run(["profile", "list"])
        if not isinstance(profiles, list) or any(
            not isinstance(item, dict)
            or str(item.get("name", "")).casefold() == profile.casefold()
            or item.get("appId") == app_id
            for item in profiles
        ):
            raise ValueError(
                "Use a fresh name or bind an existing profile without --import-app"
            )
        secret = hidden("请输入 App Secret（仅交给本机官方 CLI，隐藏输入） ")
        if not secret or any(c.isspace() for c in secret):
            raise ValueError("Invalid credential")
        run(
            [
                "config",
                "init",
                "--name",
                profile,
                "--brand",
                "feishu",
                "--app-id",
                app_id,
                "--app-secret-stdin",
            ],
            secret=secret + "\n",
        )
        del secret
    dest = identify(profile, app_id)
    if hidden("确认应用所有者是你本人，输入 YES 绑定（不会发消息） ") != "YES":
        raise ValueError("Binding cancelled")
    return dest


def deliver(dest, key, text):
    data = run(
        [
            "--profile",
            dest.profile,
            "im",
            "+messages-send",
            "--as",
            "bot",
            "--user-id",
            dest.owner,
            "--text",
            text,
            "--idempotency-key",
            key,
            "--format",
            "json",
        ]
    )
    mid = data.get("message_id") if isinstance(data, dict) else None
    if not isinstance(mid, str) or not mid.strip():
        raise ValueError("Missing Feishu receipt")
    return mid
